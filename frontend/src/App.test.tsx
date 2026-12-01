import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App";

describe("frontend foundation", () => {
  it("renders the application root", () => {
    render(<App />);

    expect(screen.getByRole("main", { name: "Receipt Calendar" })).toBeInTheDocument();
  });

  it("shows the receipt scanner below the calendar", async () => {
    render(<App />);

    expect(await screen.findByRole("heading", { name: /November 2026/i })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /scan a receipt/i })).toBeInTheDocument();
  });

  it("shows clear navigation and upload guidance", async () => {
    render(<App />);

    expect(screen.getByText(/your receipts, organized/i)).toBeInTheDocument();
    expect(screen.getByText(/upload a jpeg or png/i)).toBeInTheDocument();
  });
});
