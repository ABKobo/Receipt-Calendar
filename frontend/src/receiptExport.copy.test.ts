import { describe, expect, it } from "vitest";
import { receiptCsv } from "./receiptExport";

describe("receipt CSV export", () => {
  it("creates a copyable date, item, price, and note table", () => {
    const result = receiptCsv({
      receipt_date: "1234-12-12",
      notes: "note",
      items: [{ name: "paper", amount: 2000 }],
    });
    expect(result).toContain("1234/12/12,paper,\"2,000\",note");
  });
});
