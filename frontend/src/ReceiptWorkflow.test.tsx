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

    expect(await screen.findByText("manual")).toBeInTheDocument();
    expect(screen.getByText("api_key_missing")).toBeInTheDocument();
  });
});
