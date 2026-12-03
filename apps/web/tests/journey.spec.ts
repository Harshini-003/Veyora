import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

test("public demo loads computed demand and inventory", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Predict the unseen/ })).toBeVisible();
  if (process.env.VEYORA_SCREENSHOTS && test.info().project.name === "desktop") {
    await page.screenshot({ path: "../../docs/screenshots/landing.png", animations: "disabled" });
  }
  await page.getByRole("link", { name: "View Interactive Demo" }).click();
  await expect(page.getByRole("heading", { name: "Executive Overview" })).toBeVisible();
  await expect(page.getByText("Units sold", { exact: true })).toBeVisible();
  if (process.env.VEYORA_SCREENSHOTS && test.info().project.name === "desktop") {
    await page.screenshot({ path: "../../docs/screenshots/sample-workspace.png", animations: "disabled" });
  }
  await page.getByLabel("Product").selectOption("Atlas");
  await page.getByRole("button", { name: "Inventory", exact: true }).click();
  await expect(page.getByRole("cell", { name: "Critical shortage" })).toBeVisible();
  expect(errors).toEqual([]);
});

test("private analyst imports, forecasts, simulates, exports and signs out", async ({ page }) => {
  test.skip(test.info().project.name === "mobile", "Desktop covers the complete analyst workflow.");
  await page.goto("/workspace");
  await page.getByRole("button", { name: "Create an account" }).click();
  await page.getByLabel("Email").fill(`${randomUUID()}@example.test`);
  await page.getByLabel("Password").fill("A-long-test-password-42");
  await page.getByRole("button", { name: "Create account", exact: true }).click();
  await page.getByRole("button", { name: "Data Studio", exact: true }).click();
  await page.locator('input[type="file"]').setInputFiles({
    name: "retail.csv", mimeType: "text/csv",
    buffer: Buffer.from("date,product,quantity,price,currency\n2025-01-01,Atlas,2,9,USD\n"),
  });
  await page.getByRole("button", { name: "Preview file" }).click();
  await expect(page.getByRole("heading", { name: "Preview · 1 rows" })).toBeVisible();
  await page.getByRole("button", { name: "Approve cleaning and import" }).click();
  await expect(page.getByLabel("Dataset").locator("option:checked")).toHaveText("retail.csv");
  await page.getByRole("button", { name: "Exploratory Analysis", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Descriptive statistics" })).toBeVisible();
  await page.getByLabel("Dataset").selectOption("demo");
  await page.getByRole("button", { name: "Forecast Lab", exact: true }).click();
  await page.getByRole("button", { name: "Run forecast" }).click();
  await expect(page.getByText("Forecast status · completed")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByRole("columnheader", { name: "Validation mae" })).toBeVisible();
  await page.getByRole("button", { name: "Customer Intelligence", exact: true }).click();
  await page.getByRole("button", { name: "Segment customers" }).click();
  await expect(page.getByText(/Reference date/)).toBeVisible({ timeout: 20_000 });
  await page.getByRole("button", { name: "What-if Simulator", exact: true }).click();
  await page.getByLabel("Stock", { exact: true }).fill("200");
  await page.getByRole("button", { name: "Calculate scenario" }).click();
  await expect(page.getByRole("cell", { name: "Shortage units" })).toBeVisible();
  await page.getByRole("button", { name: "Reports", exact: true }).click();
  const downloaded = page.waitForEvent("download");
  await page.getByRole("link", { name: "CSV ↓" }).first().click();
  expect((await downloaded).suggestedFilename()).toBe("veyora-demand.csv");
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByLabel("Animation").selectOption("off");
  await expect(page.locator(".workspace")).toHaveAttribute("data-motion", "off");
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("heading", { name: "Sign in to VEYORA" })).toBeVisible();
});
