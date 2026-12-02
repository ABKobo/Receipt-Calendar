from datetime import date, datetime
import csv
import io
import os
import re
import json
import io
from pathlib import Path

from fastapi import Body, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import PlainTextResponse
from fastapi.responses import Response

from real_receipt_analyzer import RealReceiptAnalyzer
from receipt_analysis_workflow import analyze_receipt_workflow
from receipt_repository import ReceiptRepository
from vision_receipt_analyzer import MAX_IMAGE_BYTES, _is_supported_image


app = FastAPI()
receipt_analyzer = RealReceiptAnalyzer()
receipt_repository = ReceiptRepository(
    os.getenv("RECEIPT_DB_PATH", "receipt_calendar.sqlite3")
)
from openai_vision_client import OpenAIVisionClient, OpenAIVisionClientError
ledger_client = OpenAIVisionClient()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/receipts/analyze")
async def analyze_receipt(image: UploadFile = File(...)) -> dict:
    image_bytes = await image.read(MAX_IMAGE_BYTES + 1)
    if not image_bytes:
        raise HTTPException(status_code=400, detail="image is empty")
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="image is too large")
    if not _is_supported_image(image_bytes):
        raise HTTPException(status_code=415, detail="unsupported image format")

    try:
        results = analyze_receipt_workflow([image_bytes], receipt_analyzer)
    except Exception as error:
        raise HTTPException(status_code=422, detail="receipt analysis failed") from error

    if len(results) != 1 or not isinstance(results[0], dict):
        raise HTTPException(status_code=502, detail="receipt analysis failed")
    return results[0]


def _validate_confirm_payload(receipt: object) -> dict:
    required = {
        "receipt_date",
        "store_name",
        "store_category",
        "items",
        "total_amount",
    }
    if not isinstance(receipt, dict) or not required.issubset(receipt):
        raise HTTPException(status_code=400, detail="invalid receipt")
    if not isinstance(receipt["items"], list) or not receipt["items"]:
        raise HTTPException(status_code=400, detail="invalid receipt items")
    return receipt


@app.post("/receipts/confirm")
def confirm_receipt(receipt: dict = Body(...)) -> dict:
    confirmed = _validate_confirm_payload(receipt.copy())
    confirmed["status"] = "confirmed"
    try:
        receipt_id = receipt_repository.save_confirmed(confirmed)
        saved = receipt_repository.get_by_id(receipt_id)
    except Exception as error:
        raise HTTPException(status_code=422, detail="receipt confirmation failed") from error
    if saved is None:
        raise HTTPException(status_code=422, detail="receipt confirmation failed")
    return saved


@app.get("/receipts")
def list_receipts() -> list[dict]:
    try:
        return receipt_repository.list_confirmed()
    except Exception as error:
        raise HTTPException(status_code=503, detail="receipt retrieval failed") from error


@app.get("/receipts/export", response_class=PlainTextResponse)
def export_receipts(format: str = Query(...)) -> PlainTextResponse:
    if format not in {"csv", "tsv"}:
        raise HTTPException(status_code=400, detail="unsupported export format")
    try:
        receipts = receipt_repository.list_confirmed()
    except Exception as error:
        raise HTTPException(status_code=503, detail="receipt export failed") from error

    output = io.StringIO(newline="")
    delimiter = "\t" if format == "tsv" else ","
    fields = [
        "receipt_date",
        "store_name",
        "store_category",
        "item_name",
        "quantity",
        "unit_price",
        "amount",
        "total_amount",
        "source",
        "status",
    ]
    writer = csv.DictWriter(output, fieldnames=fields, delimiter=delimiter)
    writer.writeheader()
    for receipt in receipts:
        for item in receipt.get("items", []):
            writer.writerow(
                {
                    "receipt_date": receipt.get("receipt_date"),
                    "store_name": receipt.get("store_name"),
                    "store_category": receipt.get("store_category"),
                    "item_name": item.get("name"),
                    "quantity": item.get("quantity"),
                    "unit_price": item.get("unit_price"),
                    "amount": item.get("amount"),
                    "total_amount": receipt.get("total_amount"),
                    "source": receipt.get("source"),
                    "status": receipt.get("status"),
                }
            )
    return PlainTextResponse(
        output.getvalue(),
        media_type="text/tab-separated-values" if format == "tsv" else "text/csv",
        headers={"Content-Disposition": f'attachment; filename="receipts.{format}"'},
    )


def _ledger_extension(filename: str | None) -> str:
    suffix = Path(filename or "").suffix.lower()
    if suffix not in {".csv", ".tsv", ".xlsx"}:
        raise HTTPException(status_code=415, detail="unsupported ledger format")
    return suffix


def _ledger_prompt(headers: list[str], rows: list[list[object]], receipts: list[dict]) -> str:
    return (
        "You are updating a user's bookkeeping spreadsheet. Return JSON only with an append_rows array. "
        "Each append row must have exactly the same number and order of columns as the supplied headers. "
        "Map confirmed receipt date, item name, item amount, and notes to the best matching columns. "
        "Do not include explanations or alter existing rows.\n"
        + json.dumps({"headers": headers, "sample_rows": rows[:5], "confirmed_receipts": receipts}, ensure_ascii=False, default=str)
    )


def _parse_ledger_response(content: str, headers: list[str]) -> list[list[object]]:
    if not isinstance(content, str):
        if isinstance(content, list):
            content = "".join(
                part.get("text", "") if isinstance(part, dict) else str(part)
                for part in content
            )
        else:
            content = str(content)
    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE | re.DOTALL).strip()
    try:
        result = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{\s*\"(?:append_rows|rows)\"\s*:\s*\[.*\]\s*\}", cleaned, flags=re.DOTALL)
        if not match:
            raise ValueError("invalid ledger response")
        result = json.loads(match.group(0))
    if isinstance(result, dict):
        append_rows = result.get("append_rows", result.get("rows"))
    else:
        append_rows = result
    if not isinstance(append_rows, list):
        raise ValueError("invalid ledger mapping")
    normalized = []
    for row in append_rows:
        if isinstance(row, dict):
            normalized.append([row.get(header, "") for header in headers])
        elif isinstance(row, list):
            normalized.append((row + [""] * len(headers))[: len(headers)])
        else:
            normalized.append([row] + [""] * (len(headers) - 1))
    return normalized


def _local_ledger_rows(headers: list[str], receipts: list[dict]) -> list[list[object]]:
    def value_for(header: str, receipt: dict, item: dict) -> object:
        name = header.strip().lower()
        if any(token in name for token in ("날짜", "date")):
            return receipt.get("receipt_date", "")
        if any(token in name for token in ("품목", "항목", "item", "product")):
            return item.get("name", "")
        if any(token in name for token in ("가격", "금액", "비용", "amount", "price", "cost")):
            return item.get("amount", "")
        if any(token in name for token in ("비고", "메모", "note", "memo")):
            return receipt.get("notes") or ""
        if any(token in name for token in ("수량", "qty", "quantity")):
            return item.get("quantity", "")
        return ""

    return [
        [value_for(header, receipt, item) for header in headers]
        for receipt in receipts
        for item in (receipt.get("items") or [{}])
    ]


def _date_column(headers: list[str]) -> int | None:
    for index, header in enumerate(headers):
        lowered = header.strip().lower()
        if "날짜" in lowered or "date" in lowered:
            return index
    return None


def _date_value(value: object) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        for pattern in ("%Y-%m-%d", "%m-%d-%Y", "%m/%d/%Y", "%Y/%m/%d"):
            try:
                return datetime.strptime(value.strip()[:10], pattern).date()
            except ValueError:
                continue
    return None


def _format_xlsx_date(value: object, reference: object) -> object:
    parsed = _date_value(value)
    if parsed is None:
        return value
    if isinstance(reference, (datetime, date)):
        return datetime(parsed.year, parsed.month, parsed.day)
    if isinstance(reference, str) and len(reference) >= 10:
        if reference[2:3] == "-" and reference[5:6] == "-":
            return parsed.strftime("%m-%d-%Y")
        if reference[2:3] == "/" and reference[5:6] == "/":
            return parsed.strftime("%m/%d/%Y")
    return parsed.strftime("%m-%d-%Y")


def _insert_xlsx_rows_by_date(sheet, headers: list[str], rows: list[list[object]]) -> None:
    date_index = _date_column(headers)
    if date_index is None:
        for row in rows:
            sheet.append(row)
        return
    existing = list(sheet.iter_rows(min_row=2, values_only=True))
    reference = next((row[date_index] for row in existing if row[date_index] not in (None, "")), None)
    normalized = []
    for row in rows:
        values = list(row)
        values[date_index] = _format_xlsx_date(values[date_index], reference)
        normalized.append(values)
    combined = [list(row) for row in existing] + normalized
    combined.sort(key=lambda row: _date_value(row[date_index]) or date.max)
    for index, row in enumerate(combined, start=2):
        for column, value in enumerate(row, start=1):
            sheet.cell(index, column).value = value


@app.post("/receipts/ledger-update")
async def update_ledger(ledger: UploadFile = File(...), month: str | None = Query(None)) -> Response:
    suffix = _ledger_extension(ledger.filename)
    raw = await ledger.read(10 * 1024 * 1024 + 1)
    if len(raw) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="ledger is too large")
    try:
        from openpyxl import load_workbook
        if suffix == ".xlsx":
            workbook = load_workbook(io.BytesIO(raw))
            sheet = workbook.active
            rows = list(sheet.iter_rows(values_only=True))
            headers = [str(value or "") for value in (rows[0] if rows else [])]
            sample_rows = [list(row) for row in rows[1:6]]
        else:
            delimiter = "\t" if suffix == ".tsv" else ","
            text = raw.decode("utf-8-sig")
            parsed = list(csv.reader(io.StringIO(text), delimiter=delimiter))
            headers = parsed[0] if parsed else []
            sample_rows = parsed[1:6]
            existing_rows = parsed[1:]
        if not headers:
            raise ValueError("empty ledger")
        receipts = receipt_repository.list_confirmed()
        if month:
            receipts = [r for r in receipts if str(r.get("receipt_date", "")).startswith(f"{month}-")]
        try:
            append_rows = _parse_ledger_response(ledger_client.analyze_text(_ledger_prompt(headers, sample_rows, receipts)), headers)
        except ValueError:
            append_rows = _local_ledger_rows(headers, receipts)
        if any(not isinstance(row, list) or len(row) != len(headers) for row in append_rows):
            append_rows = _local_ledger_rows(headers, receipts)
        if suffix == ".xlsx":
            _insert_xlsx_rows_by_date(sheet, headers, append_rows)
            output = io.BytesIO()
            workbook.save(output)
            return Response(output.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f'attachment; filename="{ledger.filename}"'})
        output = io.StringIO(newline="")
        writer = csv.writer(output, delimiter="\t" if suffix == ".tsv" else ",")
        writer.writerow(headers)
        for row in (list(sheet.iter_rows(values_only=True))[1:] if suffix == ".xlsx" else existing_rows):
            writer.writerow(row)
        for row in append_rows:
            writer.writerow(row)
        return PlainTextResponse(output.getvalue(), media_type="text/tab-separated-values" if suffix == ".tsv" else "text/csv", headers={"Content-Disposition": f'attachment; filename="{ledger.filename}"'})
    except HTTPException:
        raise
    except OpenAIVisionClientError as error:
        raise HTTPException(status_code=422, detail=f"ledger update failed: llm_{error.code}") from error
    except Exception as error:
        raise HTTPException(status_code=422, detail="ledger update failed: invalid_response") from error


@app.get("/receipts/{receipt_id}")
def get_receipt(receipt_id: str) -> dict:
    try:
        receipt = receipt_repository.get_by_id(receipt_id)
    except Exception as error:
        raise HTTPException(status_code=503, detail="receipt retrieval failed") from error
    if receipt is None:
        raise HTTPException(status_code=404, detail="receipt not found")
    return receipt


@app.delete("/receipts/{receipt_id}")
def delete_receipt(receipt_id: str) -> dict[str, str]:
    try:
        deleted = receipt_repository.delete(receipt_id)
    except Exception as error:
        raise HTTPException(status_code=503, detail="receipt deletion failed") from error
    if not deleted:
        raise HTTPException(status_code=404, detail="receipt not found")
    return {"status": "deleted"}


@app.put("/receipts/{receipt_id}")
def update_receipt(receipt_id: str, receipt: dict = Body(...)) -> dict:
    updated = _validate_confirm_payload(receipt.copy())
    updated["status"] = "confirmed"
    try:
        if not receipt_repository.update_confirmed(receipt_id, updated):
            raise HTTPException(status_code=404, detail="receipt not found")
        saved = receipt_repository.get_by_id(receipt_id)
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=422, detail="receipt update failed") from error
    if saved is None:
        raise HTTPException(status_code=422, detail="receipt update failed")
    return saved


@app.get("/calendar")
def get_calendar(month: str = Query(...)) -> dict:
    if not re.fullmatch(r"\d{4}-\d{2}", month):
        raise HTTPException(status_code=400, detail="invalid month")
    try:
        date.fromisoformat(f"{month}-01")
    except ValueError as error:
        raise HTTPException(status_code=400, detail="invalid month") from error

    try:
        receipts = receipt_repository.list_confirmed()
    except Exception as error:
        raise HTTPException(status_code=503, detail="calendar retrieval failed") from error

    days = {}
    for receipt in receipts:
        receipt_date = receipt.get("receipt_date")
        if isinstance(receipt_date, str) and receipt_date.startswith(f"{month}-"):
            days.setdefault(receipt_date, []).append(receipt)
    total_amount = sum(
        receipt.get("total_amount") or 0
        for receipt in receipts
        if isinstance(receipt.get("receipt_date"), str)
        and receipt["receipt_date"].startswith(f"{month}-")
    )
    return {"month": month, "days": days, "total_amount": total_amount}
