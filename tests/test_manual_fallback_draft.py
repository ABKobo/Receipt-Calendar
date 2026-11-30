from manual_fallback import create_manual_fallback_draft


def test_creates_an_empty_manual_draft():
    draft = create_manual_fallback_draft("llm_timeout")

    assert draft == {
        "receipt_date": None,
        "store_name": None,
        "store_category": None,
        "items": [],
        "total_amount": None,
        "source": "manual",
        "status": "draft",
        "reason": "llm_timeout",
        "warnings": ["llm_timeout"],
    }


def test_fallback_draft_does_not_invent_receipt_values():
    draft = create_manual_fallback_draft("invalid_llm_response")

    assert draft["receipt_date"] is None
    assert draft["store_name"] is None
    assert draft["store_category"] is None
    assert draft["items"] == []
    assert draft["total_amount"] is None


def test_fallback_draft_is_not_confirmed_or_calendar_visible():
    draft = create_manual_fallback_draft("extraction_failed")

    assert draft["status"] != "confirmed"
    assert draft["status"] == "draft"
    assert draft.get("calendar_visible", False) is False


def test_fallback_reason_is_identifiable():
    draft = create_manual_fallback_draft("image_unreadable")

    assert draft["reason"] == "image_unreadable"
    assert "image_unreadable" in draft["warnings"]
