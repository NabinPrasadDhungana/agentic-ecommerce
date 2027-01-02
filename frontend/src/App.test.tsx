import React from "react";
import { render, screen } from "@testing-library/react";

import App from "./App";

jest.mock("./services/Product", () => ({
  getProductList: jest.fn().mockResolvedValue(null),
}));

test("renders storefront navigation", async () => {
  render(<App />);

  expect(screen.getByText("New Arrivals")).toBeInTheDocument();
  expect(await screen.findByText("Error retrieving products...")).toBeInTheDocument();
});
