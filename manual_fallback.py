def create_manual_fallback_draft(reason: str) -> dict:
    return {
        "receipt_date": None,
        "store_name": None,
        "store_category": None,
        "items": [],
        "total_amount": None,
        "source": "manual",
        "status": "draft",
        "reason": reason,
        "warnings": [reason],
    }
