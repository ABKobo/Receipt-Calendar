import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App";

describe("frontend foundation", () => {
  it("renders the application root", () => {
    render(<App />);

    expect(screen.getByRole("main", { name: "Receipt Calendar" })).toBeInTheDocument();
  });
});
