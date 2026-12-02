export type ExportReceipt = { receipt_date: string | null; notes?: string | null; items: { name?: string | null; amount?: number | null }[] };

function csvCell(value: string) {
  return /[",\n]/.test(value) ? `"${value.replace(/"/g, '""')}"` : value;
}

export function receiptCsv(receipt: ExportReceipt): string {
  const rows = receipt.items.map(item => [
    (receipt.receipt_date ?? "").replace(/-/g, "/"),
    item.name ?? "",
    item.amount == null ? "" : item.amount.toLocaleString("en-US"),
    receipt.notes ?? "",
  ]);
  return ["날짜,품목,가격,비고", ...rows.map(row => row.map(csvCell).join(",")), ""].join("\n");
}

export async function copyReceiptCsv(receipt: ExportReceipt) {
  await navigator.clipboard.writeText(receiptCsv(receipt));
}
