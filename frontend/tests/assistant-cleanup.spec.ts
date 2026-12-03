/** Real Chrome, normal Next proxy, authenticated disposable records, retained NLP. */
import { test, expect, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
const file = process.env.SMART_WARDROBE_ACTIVE_MINILM_BROWSER;
const info = file ? JSON.parse(fs.readFileSync(file, "utf8")) : null;
const fixture = file ? JSON.parse(fs.readFileSync(path.join(path.dirname(file), "FIXTURE.private.json"), "utf8")) : null;
test.skip(!info, "Requires disposable owned Assistant services");
const tabs = (page: Page) => page.getByRole("navigation", { name: "Outfit Assistant navigation", exact: true });
async function draft(page: Page, extra: Record<string, unknown>) {
  await page.evaluate(({ info, extra }) => {
    const token = sessionStorage.getItem("smart_wardrobe_access_token")!; const p = token.split(".");
    const session = p.length === 5 ? `v2:${p[1]}:${p[2]}:${p[3]}` : `legacy:${p[0]}:${p[1]}`;
    sessionStorage.setItem(`smart_wardrobe_interaction:${session}:wearer:${info.profile}`, JSON.stringify({ key: crypto.randomUUID(), text: "", wearerProfileId: info.profile, ...extra }));
  }, { info, extra });
}
test.beforeEach(async ({ page }) => {
  await page.addInitScript(({ token, profile }) => {
    if (!sessionStorage.getItem("smart_wardrobe_access_token")) {
      sessionStorage.setItem("smart_wardrobe_access_token", token); sessionStorage.setItem("smart_wardrobe_profile_id", profile);
      const p = token.split("."); const session = p.length === 5 ? `v2:${p[1]}:${p[2]}:${p[3]}` : `legacy:${p[0]}:${p[1]}`;
      sessionStorage.setItem("smart_wardrobe_wearer_selection:" + session, JSON.stringify({ profileId: profile, deliberate: true }));
    }
  }, info);
  await page.goto(info.site + "/assistant");
  await expect(page.getByLabel("What would you like to wear?", { exact: true })).toBeVisible();
});

test("tabs preserve unfinished text, wearer and normal browser navigation without submissions", async ({ page }) => {
  const calls: string[] = []; page.on("request", r => { if (r.method() === "POST") calls.push(new URL(r.url()).pathname); });
  await page.getByLabel("What would you like to wear?", { exact: true }).fill("I'm going shopping and would prefer a white top.");
  await expect(page.getByRole("link", { name: "Recommendation history", exact: true })).toHaveCount(0);
  for (const name of ["Preferences & clothing details", "Add feature", "Add garment rule", "Apply as a new request"]) await expect(page.getByText(name, { exact: true })).toHaveCount(0);
  await expect(page.getByRole("combobox", { name: /Garment scope|Requirement|Match|Feature/ })).toHaveCount(0);
  await tabs(page).getByRole("link", { name: "History", exact: true }).click();
  await expect(page).toHaveURL(/\/history$/); await expect(tabs(page).getByRole("link", { name: "History" })).toHaveAttribute("aria-current", "page");
  await expect(page.getByRole("navigation", { name: "Primary navigation" }).getByRole("link", { name: "Outfit Assistant", exact: true })).toHaveAttribute("aria-current", "page");
  await expect(page.locator('[aria-label="Saved recommendations"] > a')).toHaveCount(12);
  await page.goBack(); await expect(page.getByLabel("What would you like to wear?", { exact: true })).toHaveValue("I'm going shopping and would prefer a white top.");
  await page.goForward(); await expect(page).toHaveURL(/\/history$/);
  await tabs(page).getByRole("link", { name: "Assistant", exact: true }).click();
  await expect(page.getByLabel("What would you like to wear?", { exact: true })).toHaveValue("I'm going shopping and would prefer a white top.");
  expect(await page.evaluate(() => sessionStorage.getItem("smart_wardrobe_profile_id"))).toBe(info.profile);
  expect(calls).toEqual([]);
});

test("history direct links, pagination, search and opening are read-only", async ({ page }) => {
  const writes: string[] = []; page.on("request", r => { if (["POST", "PUT", "PATCH", "DELETE"].includes(r.method())) writes.push(r.url()); });
  await page.goto(info.site + "/history"); await expect(page.locator('[aria-label="Saved recommendations"] > a')).toHaveCount(12);
  await page.getByRole("button", { name: "Next", exact: true }).click(); await expect(page.getByText("Page 2 of 2", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Previous", exact: true }).click();
  await page.getByLabel("Search your requests", { exact: true }).fill("no-such-request-private-control"); await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.getByRole("heading", { name: "No matching requests" })).toBeVisible();
  await page.getByLabel("Search your requests", { exact: true }).fill("black trousers"); await page.getByRole("button", { name: "Search", exact: true }).click();
  await page.locator('[aria-label="Saved recommendations"] > a').first().click();
  await expect(page.getByRole("heading", { name: "Your past recommendation" })).toBeVisible();
  await expect(page.getByTestId("recommendation-result")).toBeVisible();
  await expect(page.getByRole("button", { name: /Like this outfit|Dislike this outfit|Suggest another outfit|Save as outfit/ })).toHaveCount(0);
  const details = page.getByRole("group", { name: "View selection details", exact: true });
  await expect(details).not.toHaveAttribute("open", ""); await details.locator("summary").click();
  await expect(details.getByText("Overall ranking score", { exact: true })).toBeVisible();
  await expect(details).not.toContainText(/wardrobe_quality|policy_version|3\/5|numerator|weighted term/);
  expect(writes).toEqual([]);
});

test("pending typed conditions survive tabs without automatic submission", async ({ page }) => {
  const attributes = { version: "attribute-conditions-1.0.0", groups: [{ id: "g01", role: "lower", quantifier: "exists", conditions: [{ id: "c01", attribute: "pattern", operator: "in", values: ["plain"] }] }] };
  await draft(page, { text: "I need black trousers.", submitted: "I need black trousers.", attributeDraftVersion: "assistant-attribute-draft-1.0.0", attributeConditions: attributes });
  let calls = 0; let sent: Record<string, unknown> | undefined;
  await page.route("**/api/v1/recommendations?pipeline=integrated", async route => { calls++; sent = route.request().postDataJSON(); await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "Controlled pending-request failure" }) }); });
  await page.reload(); await expect(page.getByRole("region", { name: "Saved clothing requirements" })).toBeVisible();
  await tabs(page).getByRole("link", { name: "History", exact: true }).click(); await tabs(page).getByRole("link", { name: "Assistant", exact: true }).click();
  await expect(page.getByText("These saved conditions remain part of this request.", { exact: false })).toBeVisible(); expect(calls).toBe(0);
  await page.getByRole("button", { name: "Retry same request", exact: true }).click();
  await expect(page.getByText("Controlled pending-request failure", { exact: true }).first()).toBeVisible();
  expect(calls).toBe(1); expect(sent?.attribute_conditions).toEqual(attributes);
});

test("normal retained-language request, rating, alternative, save and visualisation link", async ({ page }) => {
  const errors: string[] = []; page.on("pageerror", e => errors.push(e.message));
  let generations = 0; page.on("request", r => { if (r.method() === "POST" && new URL(r.url()).pathname === "/api/v1/recommendations") generations++; });
  await page.getByLabel("What would you like to wear?", { exact: true }).fill("I need black trousers."); await page.getByRole("button", { name: "Suggest an outfit", exact: true }).click();
  const result = page.getByTestId("recommendation-result"); await expect(result).toBeVisible();
  await expect(result.getByRole("region", { name: "Why this outfit", exact: true })).toContainText("Matches your requirements");
  await result.getByRole("button", { name: "Like this outfit", exact: true }).click(); await expect(result.getByText("Liked outfit saved.", { exact: true })).toBeVisible();
  await result.getByRole("button", { name: "Dislike this outfit", exact: true }).click(); await expect(result.getByRole("button", { name: "Dislike this outfit", exact: true })).toHaveAttribute("aria-pressed", "true");
  await result.getByRole("button", { name: "Clear feedback", exact: true }).click(); await expect(result.getByText("Outfit rating cleared.", { exact: true })).toBeVisible();
  const previousId = await result.getAttribute("data-recommendation-id");
  await result.getByRole("button", { name: "Suggest another outfit", exact: true }).click();
  await expect(result).not.toHaveAttribute("data-recommendation-id", previousId!);
  await expect(result.getByRole("button", { name: "Save as outfit", exact: true })).toBeEnabled(); expect(generations).toBe(2);
  await result.getByRole("button", { name: "Save as outfit", exact: true }).click(); await expect(result.getByRole("button", { name: "Saved as outfit", exact: true })).toBeVisible();
  await expect(result.getByRole("link", { name: "Visualise outfit", exact: true })).toHaveAttribute("href", /\/try-on\?recommendation=/);
  const details = result.getByRole("group", { name: "View selection details", exact: true }); await details.locator("summary").click();
  await expect(details.getByText("Request relevance", { exact: true })).toBeVisible();
  await expect(details.getByRole("heading", { name: "Compatibility factors", exact: true })).toBeVisible();
  expect(errors).toEqual([]);
});

test("in-flight result completes across tabs without another POST", async ({ page }) => {
  let deliver!: () => void; const held = new Promise<void>(resolve => { deliver = resolve; });
  let ready!: () => void; const received = new Promise<void>(resolve => { ready = resolve; }); let calls = 0;
  await page.route("**/api/v1/recommendations?pipeline=integrated", async route => { calls++; const response = await route.fetch(); ready(); await held; await route.fulfill({ response }); });
  await page.getByLabel("What would you like to wear?", { exact: true }).fill("I need black trousers."); await page.getByRole("button", { name: "Suggest an outfit", exact: true }).click();
  await received; await tabs(page).getByRole("link", { name: "History", exact: true }).click(); deliver();
  await expect.poll(async () => page.evaluate(() => Object.keys(sessionStorage).filter(k => k.startsWith("smart_wardrobe_interaction:")).some(k => JSON.parse(sessionStorage.getItem(k)!).chatId))).toBeTruthy();
  await tabs(page).getByRole("link", { name: "Assistant", exact: true }).click(); await expect(page.getByTestId("recommendation-result")).toBeVisible(); expect(calls).toBe(1);
});

test("legacy score omission and negative outcomes stay distinct on mobile", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const retained = fixture.records[0], id = retained.chat_id;
  await page.route(`**/api/v1/chats/${id}*`, async route => { const response = await route.fetch(); const body = await response.json(); delete body.recommendation.score_metadata; delete body.recommendation.scoring_display; await route.fulfill({ response, json: body }); });
  await page.goto(info.site + "/history/" + id); await page.getByText("View selection details", { exact: true }).click();
  await expect(page.getByText("Detailed scores were not recorded in a supported format for this saved result. They have not been recalculated.", { exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await tabs(page).getByRole("link", { name: "Assistant", exact: true }).click();
  await page.route("**/api/v1/recommendations?pipeline=integrated", route => route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ outcome: "ClarificationRequired", status: "ClarificationRequired", complete: false, contextual_message: "Please say whether you are giving or attending the presentation." }) }));
  await page.getByLabel("What would you like to wear?", { exact: true }).fill("Presentation clarification control"); await page.getByRole("button", { name: "Suggest an outfit", exact: true }).click();
  await expect(page.getByTestId("recommendation-result")).toHaveCount(0); await expect(page.getByRole("alert")).toBeVisible();
});
