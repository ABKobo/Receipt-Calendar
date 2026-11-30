from openai_vision_client import OpenAIVisionClient
from vision_receipt_analyzer import analyze_receipt_image


class RealReceiptAnalyzer:
    def __init__(self, client=None, api_key: str | None = None):
        self.client = client or OpenAIVisionClient()
        self.api_key = api_key

    def analyze(self, image: bytes) -> dict:
        return analyze_receipt_image(image, self.client, self.api_key)
