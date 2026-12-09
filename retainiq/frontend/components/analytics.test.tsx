// @vitest-environment jsdom

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import { Metric, HealthDistribution } from "./analytics";

afterEach(cleanup);
test("renders responsive metric labels and missing values", () => {
  render(<Metric id="mrr" amount={null} definition="Recurring subscription revenue." french />);
  expect(screen.getByText("Revenu mensuel récurrent")).toBeTruthy();
  expect(screen.getByText("—")).toBeTruthy();
});
test("renders counts behind health distribution", () => {
  render(<HealthDistribution data={{Healthy: 12, Watch: 5, "At risk": 3}} french={false}/>);
  expect(screen.getByText("12")).toBeTruthy();
  expect(screen.getByText("At risk")).toBeTruthy();
});
