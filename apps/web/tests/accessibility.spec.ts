import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test.describe("public accessibility checks", () => {
  for (const [name, path, ready] of [
    ["landing", "/", /Predict the unseen/],
    ["sign in", "/workspace", /Sign in to VEYORA/],
    ["sample overview", "/workspace?demo=1", /Executive Overview/],
  ] as const) {
    test(name, async ({ page }) => {
      await page.emulateMedia({ reducedMotion: "reduce" });
      await page.goto(path);
      await expect(page.getByRole("heading", { name: ready })).toBeVisible();
      if (name === "sample overview") await expect(page.getByText("Units sold", { exact: true })).toBeVisible();
      await page.keyboard.press("Tab");
      await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
      const scan = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
      expect(scan.violations.map(issue => ({ id: issue.id, nodes: issue.nodes.map(node => node.target) }))).toEqual([]);
    });
  }
});
