import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

test("capture final product screens", async ({ page }) => {
  test.skip(!process.env.VEYORA_FINAL_REVIEW || test.info().project.name !== "desktop");
  test.setTimeout(150_000);
  const screenshotDirectory = process.env.VEYORA_REVIEW_SCREENSHOTS_DIR ?? "../../docs/screenshots/final";
  const unexpected: string[] = [];
  page.on("pageerror", error => unexpected.push(error.message));
  page.on("response", response => {
    const url = new URL(response.url());
    if (url.origin === new URL(page.url()).origin && response.status() >= 400 &&
        !(url.pathname === "/api/v1/auth/me" && response.status() === 401)) {
      unexpected.push(`${response.status()} ${url.pathname}`);
    }
  });
  page.on("requestfailed", request => {
    const url = new URL(request.url());
    const failure = request.failure()?.errorText;
    if (url.origin === new URL(page.url()).origin && failure !== "net::ERR_ABORTED") {
      unexpected.push(`${failure} ${url.pathname}`);
    }
  });
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  const shot = (name: string, fullPage = false) =>
    page.screenshot({ path: screenshotDirectory + "/" + name + ".png", fullPage, animations: "disabled" });
  const button = (name: string) => page.getByRole("button", { name, exact: true });
  const heading = (name: string) => page.getByRole("heading", { name, exact: true });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Predict the unseen/ })).toBeVisible();
  await page.evaluate(() => document.fonts.ready.then(() => undefined));
  await page.locator(".skip").focus();
  await expect(page.locator(".skip")).toBeFocused();
  await page.locator(".skip").blur();
  await shot("01-landing-page", true);
  await shot("02-hero");
  await page.goto("/workspace");
  await expect(heading("Sign in to VEYORA")).toBeVisible();
  await shot("03-login");
  await button("Create an account").click();
  await shot("04-registration");
  const email = `review-${randomUUID().slice(0, 8)}@example.test`;
  const password = randomUUID();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await button("Create account").click();
  await expect(page.getByText("Units sold", { exact: true })).toBeVisible();
  await shot("05-executive-dashboard");
  await button("Data Studio").click();
  await expect(heading("Import a dataset")).toBeVisible();
  await shot("06-data-studio");
  await page.locator('input[type="file"]').setInputFiles({
    name: "synthetic-review-sample.csv", mimeType: "text/csv",
    buffer: Buffer.from("date,product,quantity,price,currency\n2025-01-01,Atlas,2,9,USD\n2025-01-01,Atlas,2,9,USD\n2025-01-02,Atlas,4,9,USD\n"),
  });
  await button("Preview file").click();
  await expect(heading("Preview · 3 rows")).toBeVisible();
  await button("Approve cleaning and import").click();
  await expect(page.getByLabel("Dataset").locator("option:checked")).toHaveText("synthetic-review-sample.csv");
  await expect(heading("Data quality")).toBeVisible();
  await shot("07-dataset-quality", true);
  await page.getByLabel("Dataset").selectOption("demo");
  await button("Exploratory Analysis").click();
  await expect(heading("Descriptive statistics")).toBeVisible();
  await shot("08-exploratory-analysis", true);
  await button("Forecast Lab").click();
  await page.getByRole("checkbox", { name: /Include SARIMA/ }).check();
  await button("Run forecast").click();
  await expect(page.getByText("Forecast status · completed")).toBeVisible({ timeout: 60_000 });
  await expect(heading("XGBoost feature contributions")).toBeVisible();
  await expect(page.getByText("80% prediction intervals", { exact: true })).toBeVisible();
  await shot("09-demand-forecasting", true);
  await page.getByRole("table").filter({ has: page.getByRole("columnheader", { name: "Validation mae" }) }).screenshot({ path: screenshotDirectory + "/10-model-comparison.png" });
  await button("Experiments").click();
  await button("Load experiment history").click();
  await expect(heading("Model registry")).toBeVisible();

  await button("Customer Intelligence").click();
  await button("Segment customers").click();
  await expect(heading("Cluster candidates")).toBeVisible();
  await shot("11-customer-segmentation");
  for (const [section, expected, image] of [
    ["Inventory", "Stock exposure by product", "12-inventory-intelligence"],
    ["Revenue", "Revenue breakdown", "13-revenue-intelligence"],
    ["Seasonality", "Monthly demand", "14-seasonal-intelligence"],
  ]) {
    await button(section).click();
    await expect(heading(expected)).toBeVisible();
    await shot(image, true);
  }
  await button("Recommendations").click();
  await button("Load recommendations").click();
  await expect(page.getByRole("cell", { name: "Critical shortage" })).toBeVisible();
  await shot("15-business-recommendations");
  await button("What-if Simulator").click();
  await page.getByLabel("Stock", { exact: true }).fill("200");
  await button("Calculate scenario").click();
  await expect(page.getByRole("cell", { name: "Shortage units" })).toBeVisible();
  await shot("16-what-if-simulator");
  await button("Reports").click();
  for (const format of ["CSV", "XLSX", "PDF"]) {
    const download = page.waitForEvent("download");
    await page.getByRole("link", { name: format + " ↓" }).first().click();
    expect((await download).suggestedFilename()).toBe("veyora-demand." + format.toLowerCase());
  }
  await shot("17-report-center");
  await button("Settings").click();
  await page.getByLabel("Animation").selectOption("off");
  await expect(page.locator(".workspace")).toHaveAttribute("data-motion", "off");
  await shot("18-settings");
  await button("Administration").click();
  await expect(page.getByRole("cell", { name: email })).toBeVisible();
  await shot("19-administration");
  await button("Sign out").click();
  await expect(heading("Sign in to VEYORA")).toBeVisible();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await button("Sign in").click();
  await expect(heading("Executive Overview")).toBeVisible();
  await button("Sign out").click();
  await page.setViewportSize({ width: 393, height: 852 });
  await page.goto("/workspace?demo=1");
  await expect(page.getByText("Units sold", { exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(394);
  await shot("20-mobile-workspace", true);
  const api = process.env.VEYORA_REVIEW_API_URL;
  if (api) {
    await page.setViewportSize({ width: 1440, height: 1000 });
    const swagger = await page.goto(api + "/docs");
    expect(swagger?.ok()).toBe(true);
    await expect(page.locator(".swagger-ui .info")).toBeVisible({ timeout: 20000 });
    await shot("21-swagger");
  }
  expect(unexpected).toEqual([]);
});
