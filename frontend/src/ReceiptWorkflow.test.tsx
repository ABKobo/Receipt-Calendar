import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "./App";

const draft = {
  receipt_date: "2026-11-05",
  store_name: "Draft Market",
  store_category: "grocery",
  items: [{ name: "Milk", quantity: 1, unit_price: null, amount: 1500 }],
  total_amount: 1500,
  source: "llm",
  status: "draft",
  reason: null,
  warnings: [],
};

describe("receipt review workflow", () => {
  it("uploads one image, shows an editable draft, and confirms it explicitly", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify(draft), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ ...draft, id: "receipt-1", status: "confirmed" }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    render(<App initialView="upload" />);
    const input = screen.getByLabelText(/receipt image/i);
    const file = new File([new Uint8Array([255, 216, 255])], "receipt.jpg", { type: "image/jpeg" });
    fireEvent.change(input, { target: { files: [file] } });
    expect(fetchMock).toHaveBeenCalledTimes(0);
    fireEvent.click(screen.getByRole("button", { name: /scan receipt/i }));

    expect(await screen.findByText(/draft/i)).toBeInTheDocument();
    const store = screen.getByLabelText(/store name/i);
    fireEvent.change(store, { target: { value: "Edited Market" } });
    expect(store).toHaveValue("Edited Market");

    fireEvent.click(screen.getByRole("button", { name: /confirm receipt/i }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2));
    expect(fetchMock.mock.calls[0][0]).toBe("/receipts/analyze");
    expect(fetchMock.mock.calls[1][0]).toBe("/receipts/confirm");
    expect(JSON.parse(fetchMock.mock.calls[1][1].body).status).toBe("draft");
    expect(await screen.findByText(/confirmed/i)).toBeInTheDocument();
  });

  it("shows a safe fallback message when analysis fails", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("bad request", { status: 502 })));

    render(<App initialView="upload" />);
    const file = new File([new Uint8Array([255, 216, 255])], "receipt.jpg", { type: "image/jpeg" });
    fireEvent.change(screen.getByLabelText(/receipt image/i), { target: { files: [file] } });
    fireEvent.click(screen.getByRole("button", { name: /scan receipt/i }));

    expect(await screen.findByText(/unable to analyze receipt/i)).toBeInTheDocument();
    expect(screen.queryByText("bad request")).not.toBeInTheDocument();
  });

  it("shows a separate safe message when confirmation fails", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify(draft), { status: 200 }))
      .mockResolvedValueOnce(new Response("invalid receipt", { status: 400 }));
    vi.stubGlobal("fetch", fetchMock);

    render(<App initialView="upload" />);
    const file = new File([new Uint8Array([255, 216, 255])], "receipt.jpg", { type: "image/jpeg" });
    fireEvent.change(screen.getByLabelText(/receipt image/i), { target: { files: [file] } });
    fireEvent.click(screen.getByRole("button", { name: /scan receipt/i }));
    fireEvent.click(await screen.findByRole("button", { name: /confirm receipt/i }));

    expect(await screen.findByText(/unable to save receipt/i)).toBeInTheDocument();
    expect(screen.queryByText("invalid receipt")).not.toBeInTheDocument();
  });

  it("shows only safe draft diagnostics", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({
      ...draft,
      source: "manual",
      reason: "api_key_missing",
      items: [],
    }), { status: 200 })));

    render(<App initialView="upload" />);
    const file = new File([new Uint8Array([255, 216, 255])], "receipt.jpg", { type: "image/jpeg" });
    fireEvent.change(screen.getByLabelText(/receipt image/i), { target: { files: [file] } });
    fireEvent.click(screen.getByRole("button", { name: /scan receipt/i }));

    expect(await screen.findByText("manual")).toBeInTheDocument();
    expect(screen.getByText("api_key_missing")).toBeInTheDocument();
  });

  it("allows editing the draft date, category, total, and item before confirmation", async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce(new Response(JSON.stringify(draft), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    render(<App initialView="upload" />);
    const file = new File([new Uint8Array([255, 216, 255])], "receipt.jpg", { type: "image/jpeg" });
    fireEvent.change(screen.getByLabelText(/receipt image/i), { target: { files: [file] } });
    fireEvent.click(screen.getByRole("button", { name: /scan receipt/i }));

    expect(await screen.findByText(/draft/i)).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/receipt date/i), { target: { value: "2026-11-06" } });
    fireEvent.change(screen.getByLabelText(/store category/i), { target: { value: "cafe" } });
    fireEvent.change(screen.getByLabelText(/total amount/i), { target: { value: "1800" } });
    fireEvent.change(screen.getByLabelText(/item 1 name/i), { target: { value: "Bread" } });

    expect(screen.getByLabelText(/receipt date/i)).toHaveValue("2026-11-06");
    expect(screen.getByLabelText(/store category/i)).toHaveValue("cafe");
    expect(screen.getByLabelText(/total amount/i)).toHaveValue(1800);
    expect(screen.getByLabelText(/item 1 name/i)).toHaveValue("Bread");
  });

  it("shows scanning state and scanned image, and requires review fields before confirmation", async () => {
    let resolveAnalysis: (response: Response) => void = () => undefined;
    const fetchMock = vi.fn(() => new Promise<Response>(resolve => { resolveAnalysis = resolve; }));
    vi.stubGlobal("fetch", fetchMock);
    vi.stubGlobal("URL", { ...URL, createObjectURL: vi.fn(() => "blob:receipt-preview") });
    render(<App initialView="upload" />);
    const file = new File([new Uint8Array([255, 216, 255])], "receipt.jpg", { type: "image/jpeg" });
    fireEvent.change(screen.getByLabelText(/receipt image/i), { target: { files: [file] } });
    fireEvent.click(screen.getByRole("button", { name: /scan receipt/i }));
    expect(screen.getByText(/scanning/i)).toBeInTheDocument();
    resolveAnalysis(new Response(JSON.stringify({ ...draft, receipt_date: null, total_amount: null, items: [{ name: null, quantity: null, unit_price: null, amount: null }] }), { status: 200 }));
    expect(await screen.findByAltText(/scanned receipt/i)).toBeInTheDocument();
    const confirm = screen.getByRole("button", { name: /confirm receipt/i });
    expect(confirm).toBeDisabled();
    fireEvent.change(screen.getByLabelText(/receipt date/i), { target: { value: "2026-11-05" } });
    fireEvent.change(screen.getByLabelText(/total amount/i), { target: { value: "1500" } });
    fireEvent.change(screen.getByLabelText(/item 1 name/i), { target: { value: "Milk" } });
    fireEvent.change(screen.getByLabelText(/item 1 quantity/i), { target: { value: "1" } });
    fireEvent.change(screen.getByLabelText(/item 1 amount/i), { target: { value: "1500" } });
    expect(confirm).not.toBeDisabled();
  });
});
