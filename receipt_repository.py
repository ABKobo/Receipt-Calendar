import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path


class ReceiptRepository:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_schema()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize_schema(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS receipts (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    receipt_date TEXT NOT NULL,
                    store_name TEXT,
                    store_category TEXT,
                    total_amount INTEGER,
                    source TEXT,
                    status TEXT NOT NULL,
                    reason TEXT,
                    warnings TEXT NOT NULL,
                    notes TEXT
                );
                CREATE TABLE IF NOT EXISTS receipt_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    receipt_id TEXT NOT NULL,
                    name TEXT,
                    quantity INTEGER,
                    unit_price INTEGER,
                    amount INTEGER,
                    item_order INTEGER NOT NULL,
                    FOREIGN KEY (receipt_id) REFERENCES receipts(id) ON DELETE CASCADE
                );
                """
            )
            columns = {row[1] for row in connection.execute("PRAGMA table_info(receipts)")}
            if "notes" not in columns:
                connection.execute("ALTER TABLE receipts ADD COLUMN notes TEXT")

    def schema_ready(self) -> bool:
        with self._connect() as connection:
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
        return {"receipts", "receipt_items"}.issubset(tables)

    def save_confirmed(self, receipt: dict) -> str:
        if receipt.get("status") != "confirmed":
            raise ValueError("only confirmed receipts can be saved")

        receipt_id = uuid.uuid4().hex
        created_at = datetime.now(timezone.utc).isoformat()
        warnings = receipt.get("warnings") or []

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO receipts
                    (id, created_at, receipt_date, store_name, store_category,
                    total_amount, source, status, reason, warnings, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    receipt_id,
                    created_at,
                    receipt.get("receipt_date"),
                    receipt.get("store_name"),
                    receipt.get("store_category"),
                    receipt.get("total_amount"),
                    receipt.get("source"),
                    receipt["status"],
                    receipt.get("reason"),
                    json.dumps(warnings),
                    receipt.get("notes") or None,
                ),
            )
            for item_order, item in enumerate(receipt.get("items") or []):
                connection.execute(
                    """
                    INSERT INTO receipt_items
                        (receipt_id, name, quantity, unit_price, amount, item_order)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        receipt_id,
                        item.get("name"),
                        item.get("quantity"),
                        item.get("unit_price"),
                        item.get("amount"),
                        item_order,
                    ),
                )
        return receipt_id

    def get_by_id(self, receipt_id: str) -> dict | None:
        with self._connect() as connection:
            receipt = connection.execute(
                "SELECT * FROM receipts WHERE id = ?", (receipt_id,)
            ).fetchone()
            if receipt is None:
                return None
            items = connection.execute(
                """
                SELECT name, quantity, unit_price, amount
                FROM receipt_items
                WHERE receipt_id = ?
                ORDER BY item_order
                """,
                (receipt_id,),
            ).fetchall()
        result = dict(receipt)
        result["warnings"] = json.loads(result["warnings"])
        result["items"] = [dict(item) for item in items]
        return result

    def delete(self, receipt_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM receipts WHERE id = ?", (receipt_id,))
            return cursor.rowcount == 1

    def update_confirmed(self, receipt_id: str, receipt: dict) -> bool:
        if receipt.get("status") != "confirmed":
            raise ValueError("only confirmed receipts can be updated")
        with self._connect() as connection:
            exists = connection.execute("SELECT 1 FROM receipts WHERE id = ?", (receipt_id,)).fetchone()
            if exists is None:
                return False
            connection.execute(
                """UPDATE receipts SET receipt_date=?, store_name=?, store_category=?,
                   total_amount=?, source=?, status=?, reason=?, warnings=?, notes=? WHERE id=?""",
                (receipt.get("receipt_date"), receipt.get("store_name"), receipt.get("store_category"),
                 receipt.get("total_amount"), receipt.get("source"), "confirmed", receipt.get("reason"),
                 json.dumps(receipt.get("warnings") or []), receipt.get("notes") or None, receipt_id),
            )
            connection.execute("DELETE FROM receipt_items WHERE receipt_id = ?", (receipt_id,))
            for item_order, item in enumerate(receipt.get("items") or []):
                connection.execute(
                    """INSERT INTO receipt_items (receipt_id, name, quantity, unit_price, amount, item_order)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (receipt_id, item.get("name"), item.get("quantity"), item.get("unit_price"), item.get("amount"), item_order),
                )
        return True

    def list_confirmed(self) -> list[dict]:
        with self._connect() as connection:
            ids = connection.execute(
                "SELECT id FROM receipts WHERE status = 'confirmed' ORDER BY created_at"
            ).fetchall()
        return [self.get_by_id(row["id"]) for row in ids]

    def list_calendar(self, receipt_date: str) -> list[dict]:
        with self._connect() as connection:
            ids = connection.execute(
                """
                SELECT id FROM receipts
                WHERE receipt_date = ? AND status = 'confirmed'
                ORDER BY created_at
                """,
                (receipt_date,),
            ).fetchall()
        return [self.get_by_id(row["id"]) for row in ids]
