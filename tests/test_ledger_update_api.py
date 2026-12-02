import io
import json
import zipfile

from fastapi.testclient import TestClient

import app as app_module
from app import app
from receipt_repository import ReceiptRepository


def receipt_payload():
    return {
        "receipt_date": "2026-11-05",
        "store_name": "Market",
        "store_category": "grocery",
        "items": [{"name": "Milk", "quantity": 1, "unit_price": None, "amount": 1500}],
        "total_amount": 1500,
        "source": "manual",
        "status": "confirmed",
        "reason": None,
        "warnings": [],
    }


def repository(monkeypatch, tmp_path):
    value = ReceiptRepository(tmp_path / "ledger.sqlite3")
    value.save_confirmed(receipt_payload())
    monkeypatch.setattr(app_module, "receipt_repository", value, raising=False)
    return value


def fake_llm(monkeypatch):
    class FakeLedgerClient:
        def analyze_text(self, prompt):
            headers = json.loads(prompt[prompt.index("{"):])["headers"]
            row = ["2026-11-05", "Milk", 1500, ""][: len(headers)]
            return json.dumps({"header_row": 0, "append_rows": [row]})

    monkeypatch.setattr(app_module, "ledger_client", FakeLedgerClient(), raising=False)


def test_csv_ledger_update_uses_llm_rows_and_returns_download(monkeypatch, tmp_path):
    repository(monkeypatch, tmp_path)
    fake_llm(monkeypatch)
    response = TestClient(app).post(
        "/receipts/ledger-update",
        files={"ledger": ("book.csv", "날짜,품목,가격,비고\n".encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 200
    assert "Milk" in response.text
    assert response.headers["content-disposition"].endswith('"book.csv"')


def test_tsv_ledger_update_preserves_delimiter(monkeypatch, tmp_path):
    repository(monkeypatch, tmp_path)
    fake_llm(monkeypatch)
    response = TestClient(app).post(
        "/receipts/ledger-update",
        files={"ledger": ("book.tsv", "날짜\t품목\t가격\n".encode("utf-8"), "text/tab-separated-values")},
    )
    assert response.status_code == 200
    assert "\tMilk\t" in response.text


def test_xlsx_ledger_update_returns_xlsx_without_persisting_original(monkeypatch, tmp_path):
    from openpyxl import Workbook, load_workbook

    repository(monkeypatch, tmp_path)
    fake_llm(monkeypatch)
    workbook = Workbook()
    workbook.active.append(["날짜", "품목", "가격", "비고"])
    source = io.BytesIO()
    workbook.save(source)
    response = TestClient(app).post(
        "/receipts/ledger-update",
        files={"ledger": ("book.xlsx", source.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert response.status_code == 200
    updated = load_workbook(io.BytesIO(response.content))
    assert updated.active.cell(2, 2).value == "Milk"


def test_xlsx_ledger_update_inserts_date_sorted_and_preserves_date_style(monkeypatch, tmp_path):
    from openpyxl import Workbook, load_workbook

    repository(monkeypatch, tmp_path)
    fake_llm(monkeypatch)
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Date", "Item", "Price", "Note"])
    sheet.append(["11-02-2026", "Earlier", 100, ""])
    sheet.append(["11-24-2026", "Later", 200, ""])
    source = io.BytesIO()
    workbook.save(source)
    response = TestClient(app).post(
        "/receipts/ledger-update",
        files={"ledger": ("book.xlsx", source.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert response.status_code == 200
    updated = load_workbook(io.BytesIO(response.content), data_only=False).active
    assert [updated.cell(row, 2).value for row in range(2, 5)] == ["Earlier", "Milk", "Later"]
    assert updated.cell(3, 1).value == "11-05-2026"


def test_unsupported_ledger_format_is_rejected(monkeypatch, tmp_path):
    repository(monkeypatch, tmp_path)
    response = TestClient(app).post(
        "/receipts/ledger-update",
        files={"ledger": ("book.pdf", b"not a ledger", "application/pdf")},
    )
    assert 400 <= response.status_code < 500

