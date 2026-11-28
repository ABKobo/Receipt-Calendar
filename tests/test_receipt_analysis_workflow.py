from manual_fallback import create_manual_fallback_draft
from receipt_analysis_workflow import analyze_receipt_workflow


class FakeAnalyzer:
    def __init__(self, results):
        self.results = iter(results)
        self.images = []

    def analyze(self, image):
        self.images.append(image)
        result = next(self.results)
        if isinstance(result, Exception):
            raise result
        return result


def llm_draft(store_name):
    return {
        "receipt_date": "2026-11-28",
        "store_name": store_name,
        "store_category": "grocery",
        "items": [{"name": "Milk", "quantity": 1, "unit_price": 2500, "amount": 2500}],
        "total_amount": 2500,
        "warnings": [],
        "source": "llm",
        "status": "draft",
    }


def test_processes_one_image_into_an_unconfirmed_draft():
    image = b"image-1"
    analyzer = FakeAnalyzer([llm_draft("First Store")])

    results = analyze_receipt_workflow([image], analyzer)

    assert analyzer.images == [image]
    assert results == [llm_draft("First Store")]
    assert results[0]["status"] == "draft"
    assert results[0]["source"] == "llm"
    assert results[0].get("calendar_visible", False) is False


def test_processes_each_image_independently_without_merging_data():
    first = b"image-1"
    second = b"image-2"
    analyzer = FakeAnalyzer([llm_draft("First Store"), llm_draft("Second Store")])

    results = analyze_receipt_workflow([first, second], analyzer)

    assert analyzer.images == [first, second]
    assert [result["store_name"] for result in results] == ["First Store", "Second Store"]
    assert all(result["status"] == "draft" for result in results)


def test_one_failed_analysis_becomes_fallback_without_stopping_other_images():
    analyzer = FakeAnalyzer([RuntimeError("failed"), llm_draft("Second Store")])

    results = analyze_receipt_workflow([b"failed", b"successful"], analyzer)

    assert results[0]["source"] == "manual"
    assert results[0]["status"] == "draft"
    assert results[0]["reason"] == "workflow_analysis_failed"
    assert results[1]["store_name"] == "Second Store"
    assert results[1]["source"] == "llm"


def test_workflow_does_not_confirm_or_persist_results():
    analyzer = FakeAnalyzer([create_manual_fallback_draft("invalid_image")])

    results = analyze_receipt_workflow([b"bad-image"], analyzer)

    assert results[0]["status"] != "confirmed"
    assert results[0].get("calendar_visible", False) is False
