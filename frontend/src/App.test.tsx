import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App";

describe("frontend foundation", () => {
  it("renders the application root", () => {
    render(<App />);

    expect(screen.getByRole("main", { name: "Receipt Calendar" })).toBeInTheDocument();
  });

  it("allows a user to open the receipt review workflow from the calendar", async () => {
    render(<App />);

    expect(await screen.findByRole("heading", { name: /November 2026/i })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /review receipt/i }));

    expect(await screen.findByRole("main", { name: "Receipt Review" })).toBeInTheDocument();
  });

  it("shows clear navigation and upload guidance", async () => {
    render(<App />);

    expect(screen.getByText(/your receipts, organized/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /review receipt/i }));

    expect(await screen.findByRole("button", { name: /back to calendar/i })).toBeInTheDocument();
    expect(screen.getByText(/upload a jpeg or png/i)).toBeInTheDocument();
  });
});
