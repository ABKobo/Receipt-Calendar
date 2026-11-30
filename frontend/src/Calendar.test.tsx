import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";

const receiptA = {
  id: "receipt-a",
  receipt_date: "2026-11-05",
  store_name: "Market A",
  store_category: "grocery",
  items: [{ name: "Milk", quantity: 1, unit_price: 1500, amount: 1500 }],
  total_amount: 1500,
  source: "manual",
  status: "confirmed",
  reason: null,
  warnings: [],
};

const receiptB = {
  ...receiptA,
  id: "receipt-b",
  store_name: "Market B",
  items: [{ name: "Bread", quantity: 1, unit_price: null, amount: 2500 }],
  total_amount: 2500,
};

function calendarResponse(month: string) {
  return {
    month,
    days: month === "2026-11" ? { "2026-11-05": [receiptA, receiptB] } : {},
  };
}

function mockFetch() {
  return vi.fn((input: RequestInfo | URL) => {
    const url = String(input);
    const month = new URL(url, "http://localhost").searchParams.get("month") ?? "";
    return Promise.resolve(
      new Response(JSON.stringify(calendarResponse(month)), { status: 200 }),
    );
  });
}

describe("Calendar UI", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders the month and weekday headers", async () => {
    vi.stubGlobal("fetch", mockFetch());

    render(<App initialMonth="2026-11" />);

    expect(await screen.findByRole("heading", { name: /November 2026/i })).toBeInTheDocument();
    expect(screen.getByText("Sun")).toBeInTheDocument();
    expect(screen.getByText("Mon")).toBeInTheDocument();
    expect(screen.getByText("Sat")).toBeInTheDocument();
  });

  it("requests and displays the next and previous month", async () => {
    const fetchMock = mockFetch();
    vi.stubGlobal("fetch", fetchMock);
    render(<App initialMonth="2026-11" />);

    await screen.findByRole("heading", { name: /November 2026/i });
    fireEvent.click(screen.getByRole("button", { name: /next month/i }));
    expect(await screen.findByRole("heading", { name: /December 2026/i })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /previous month/i }));
    expect(await screen.findByRole("heading", { name: /November 2026/i })).toBeInTheDocument();

    expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining("month=2026-12"));
    expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining("month=2026-11"));
  });

  it("shows independent receipts on the same day without merging items", async () => {
    vi.stubGlobal("fetch", mockFetch());

    render(<App initialMonth="2026-11" />);

    expect(await screen.findByText("Market A")).toBeInTheDocument();
    expect(screen.getByText("Market B")).toBeInTheDocument();
    expect(screen.getByText("Milk")).toBeInTheDocument();
    expect(screen.getByText("Bread")).toBeInTheDocument();
    expect(screen.getByText("1,500")).toBeInTheDocument();
    expect(screen.getByText("2,500")).toBeInTheDocument();
  });

  it("shows an empty state when the month has no receipts", async () => {
    vi.stubGlobal("fetch", mockFetch());

    render(<App initialMonth="2026-12" />);

    expect(await screen.findByText(/no confirmed receipts/i)).toBeInTheDocument();
  });

  it("shows loading and safe error states", async () => {
    let rejectRequest: (error: Error) => void = () => undefined;
    vi.stubGlobal(
      "fetch",
      vi.fn(
        () =>
          new Promise<Response>((_, reject) => {
            rejectRequest = reject;
          }),
      ),
    );
    render(<App initialMonth="2026-11" />);
    expect(screen.getByText(/loading calendar/i)).toBeInTheDocument();

    rejectRequest(new Error("private backend detail"));
    await waitFor(() => expect(screen.getByText(/unable to load calendar/i)).toBeInTheDocument());
    expect(screen.queryByText("private backend detail")).not.toBeInTheDocument();
  });
});
