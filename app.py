from datetime import date
import csv
import io
import os
import re

from fastapi import Body, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import PlainTextResponse

from real_receipt_analyzer import RealReceiptAnalyzer
from receipt_analysis_workflow import analyze_receipt_workflow
from receipt_repository import ReceiptRepository
from vision_receipt_analyzer import MAX_IMAGE_BYTES, _is_supported_image


app = FastAPI()
receipt_analyzer = RealReceiptAnalyzer()
receipt_repository = ReceiptRepository(
    os.getenv("RECEIPT_DB_PATH", "receipt_calendar.sqlite3")
)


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
