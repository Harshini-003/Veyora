import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("public sample workspace works without the private API", async ({ page }) => {
  const origin = process.env.VEYORA_PUBLIC_TEST_URL;
  test.skip(!origin, "Requires the published or locally exported public profile.");
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("response", response => { if (response.status() >= 400 && response.url().startsWith(origin!)) errors.push(response.url()); });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto(origin!);
  await expect(page.getByRole("heading", { name: /Predict the unseen/ })).toBeVisible();
  await expect(page.getByRole("link", { name: "Sign in" })).toHaveCount(0);
  await page.getByRole("link", { name: /View Interactive Demo/ }).click();
  await expect(page.getByText("Units sold", { exact: true })).toBeVisible({ timeout: 20000 });
  const go = (label: string) => page.getByRole("button", { name: label, exact: true }).click();
  for (const section of ["Exploratory Analysis", "Inventory", "Revenue", "Seasonality", "Recommendations"]) {
    await go(section);
    await expect(page.getByRole("heading", { level: 1, name: section })).toBeVisible();
  }
  await go("Forecast Lab");
  await expect(page.getByRole("heading", { name: "Model comparison" })).toBeVisible();
  await page.getByLabel("Forecast horizon").selectOption("7");
  await expect(page.getByRole("heading", { name: "Actual versus predicted demand" })).toBeVisible();
  await go("Customer Intelligence");
  await expect(page.getByRole("heading", { name: "Cluster candidates" })).toBeVisible();
  await go("What-if Simulator");
  await page.getByLabel("Stock", { exact: true }).fill("250");
  await expect(page.getByRole("cell", { name: "Shortage units" })).toBeVisible();
  await go("Reports");
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download demand CSV" }).click();
  expect((await download).suggestedFilename()).toBe("veyora-synthetic-demand.csv");
  await go("Overview");
  const scan = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  expect(scan.violations.map(item => item.id)).toEqual([]);
  expect(errors).toEqual([]);
});
