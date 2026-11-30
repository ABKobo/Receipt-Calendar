from fastapi import FastAPI, File, HTTPException, UploadFile

from real_receipt_analyzer import RealReceiptAnalyzer
from receipt_analysis_workflow import analyze_receipt_workflow
from vision_receipt_analyzer import MAX_IMAGE_BYTES, _is_supported_image


app = FastAPI()
receipt_analyzer = RealReceiptAnalyzer()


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
