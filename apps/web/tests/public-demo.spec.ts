import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("public sample workspace works without the private API", async ({ page }) => {
  const origin = process.env.VEYORA_PUBLIC_TEST_URL;
  test.skip(!origin, "Requires the published or locally exported public profile.");
  test.setTimeout(120_000);
  const landing = new URL(origin!);
  const errors: string[] = [];
  page.on("request", request => {
    const url = new URL(request.url());
    if ((landing.protocol === "https:" && /^(localhost|127\.|\[::1\])/i.test(url.hostname)) ||
        url.pathname.includes("/api/v1/")) errors.push(`Private service request: ${url.href}`);
  });
  page.on("pageerror", error => errors.push(error.message));
  page.on("response", response => {
    if (response.status() >= 400 && new URL(response.url()).origin === landing.origin) errors.push(response.url());
  });
  page.on("requestfailed", request => {
    if (new URL(request.url()).origin === landing.origin && request.failure()?.errorText !== "net::ERR_ABORTED") {
      errors.push(request.url());
    }
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  expect((await page.goto(landing.href))?.ok()).toBe(true);
  await expect(page).toHaveTitle(/VEYORA/i);
  await expect(page.getByRole("heading", { name: /Predict the unseen/ })).toBeVisible();
  await expect(page.locator("body")).toHaveCSS("background-color", "rgb(8, 9, 8)");
  await expect(page.locator("canvas")).toBeVisible();
  await expect(page.getByRole("link", { name: "Sign in" })).toHaveCount(0);
  await page.getByRole("link", { name: "Methodology", exact: true }).click();
  await expect(page).toHaveURL(/#methodology$/);
  await page.getByRole("link", { name: /View Interactive Demo/ }).click();
  await expect(page.getByText("Units sold", { exact: true })).toBeVisible({ timeout: 20000 });
  const go = (label: string) => page.getByRole("button", { name: label, exact: true }).click();
  for (const section of ["Exploratory Analysis", "Inventory", "Revenue", "Seasonality", "Recommendations"]) {
    await go(section);
    await expect(page.getByRole("heading", { level: 1, name: section })).toBeVisible();
  }
  await go("Forecast Lab");
  await expect(page.getByRole("heading", { name: "Model comparison" })).toBeVisible();
  const forecastUrl = new URL("workspace/?section=forecast-lab", landing);
  await expect(page).toHaveURL(forecastUrl.href);
  await page.goBack();
  await expect(page.getByRole("heading", { level: 1, name: "Recommendations" })).toBeVisible();
  await page.goForward();
  await expect(page.getByRole("heading", { name: "Model comparison" })).toBeVisible();
  expect((await page.goto(forecastUrl.href))?.ok()).toBe(true);
  expect((await page.reload())?.ok()).toBe(true);
  await expect(page.getByRole("heading", { name: "Model comparison" })).toBeVisible({ timeout: 20000 });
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
  const demandChart = page.getByRole("img", { name: /^Daily units sold/ });
  const aggregateLabel = await demandChart.getAttribute("aria-label");
  await page.getByRole("combobox", { name: "Product", exact: true }).selectOption("Atlas");
  await expect(demandChart).not.toHaveAttribute("aria-label", aggregateLabel!);
  const scan = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  expect(scan.violations.map(item => item.id)).toEqual([]);
  for (const [path, heading] of [["about/", "About VEYORA"], ["privacy/", "Data handling"], ["terms/", "Use of forecasts and scenarios"]]) {
    expect((await page.goto(new URL(path, landing).href))?.ok()).toBe(true);
    await expect(page.getByRole("heading", { name: heading, exact: true })).toBeVisible();
  }
  expect(errors).toEqual([]);
});
