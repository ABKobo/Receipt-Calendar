from datetime import date
import re

from fastapi import Body, FastAPI, File, HTTPException, Query, UploadFile

from real_receipt_analyzer import RealReceiptAnalyzer
from receipt_analysis_workflow import analyze_receipt_workflow
from receipt_repository import ReceiptRepository
from vision_receipt_analyzer import MAX_IMAGE_BYTES, _is_supported_image


app = FastAPI()
receipt_analyzer = RealReceiptAnalyzer()
receipt_repository = ReceiptRepository("receipt_calendar.sqlite3")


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


@app.get("/receipts/{receipt_id}")
def get_receipt(receipt_id: str) -> dict:
    try:
        receipt = receipt_repository.get_by_id(receipt_id)
    except Exception as error:
        raise HTTPException(status_code=503, detail="receipt retrieval failed") from error
    if receipt is None:
        raise HTTPException(status_code=404, detail="receipt not found")
    return receipt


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
    return {"month": month, "days": days}
