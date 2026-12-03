/** Real Chrome and authenticated disposable SQLite. No screenshots or model calls. */
import { test, expect } from "@playwright/test";
import fs from "node:fs";
const file = process.env.SMART_WARDROBE_ACTIVE_MINILM_BROWSER;
const info = file ? JSON.parse(fs.readFileSync(file, "utf8")) : null;
test.skip(!info, "Requires owned disposable Profile services");
const headers = () => ({ Authorization: `Bearer ${info.token}`, "X-Wardrobe-Profile-Id": info.profile });
const path = "/api/v1/account/clothing-preferences";
const initial = () => ({ colours: { preference_value: { values: ["black", "grey"] }, weight: .123456789 }, styles: { preference_value: { values: ["casual", "sporty"] }, weight: .765432109 }, garment_categories: { preference_value: { values: [{ kind: "category", value: "trousers" }, { kind: "group", value: "top" }] }, weight: null }, formality: { preference_value: { values: ["casual", "smart_casual"] }, weight: 0 } });
test.beforeEach(async ({ page, request }) => {
  const view = await (await request.get(info.api + path, { headers: headers() })).json();
  expect((await request.put(info.api + path, { headers: headers(), data: { expected_revision: view.revision, groups: initial() } })).ok()).toBeTruthy();
  await page.addInitScript(({ token, profile }) => {
    if (!sessionStorage.getItem("smart_wardrobe_access_token")) {
      sessionStorage.setItem("smart_wardrobe_access_token", token); sessionStorage.setItem("smart_wardrobe_profile_id", profile);
      const parts = token.split("."); const session = parts.length === 5 ? `v2:${parts[1]}:${parts[2]}:${parts[3]}` : `legacy:${parts[0]}:${parts[1]}`;
      sessionStorage.setItem("smart_wardrobe_wearer_selection:" + session, JSON.stringify({ profileId: profile, deliberate: true }));
    }
  }, info);
  await page.goto(info.site + "/profile");
  await expect(page.getByRole("form", { name: "Clothing preferences", exact: true }).getByRole("button", { name: "Black", exact: true })).toBeVisible();
});

test("compact groups, precision, atomic persistence, staged clear and cancel", async ({ page, request }) => {
  const errors: string[] = []; page.on("pageerror", error => errors.push(error.message));
  const account = page.getByRole("form", { name: "Account information" });
  const wearer = page.getByRole("form", { name: "Wearer information" });
  const form = page.getByRole("form", { name: "Clothing preferences", exact: true });
  for (const scope of [account, wearer, form]) {
    await expect(scope.getByRole("button", { name: "Save changes", exact: true })).toBeDisabled();
    await expect(scope.getByRole("button", { name: "Cancel", exact: true })).toBeDisabled();
  }
  await expect(page.getByRole("button", { name: "Reload latest information" })).toHaveCount(0);
  const options = await (await request.get(info.api + "/api/v1/account/preference-options", { headers: headers() })).json();
  expect(options.colours).toHaveLength(14);
  await expect(form.getByRole("group", { name: "Preferred colours", exact: true }).getByRole("button")).toHaveCount(14);
  await expect(form.getByRole("group", { name: "Preferred garment categories", exact: true }).getByRole("button")).toHaveCount(options.garment_categories.length);
  await expect(form).not.toContainText("category:"); await expect(form).not.toContainText("group:");
  await expect(form.getByLabel("Colours importance", { exact: true })).not.toBeVisible();
  await form.getByText("Advanced preference importance (optional)", { exact: true }).click();
  await expect(form.getByLabel("Colours importance", { exact: true })).toHaveValue("0.1");
  await expect(form.getByLabel("Styles importance", { exact: true })).toHaveValue("0.8");
  await form.getByRole("button", { name: "White", exact: true }).click();
  await form.getByRole("button", { name: "Classic", exact: true }).click();
  await form.getByRole("button", { name: "Save changes", exact: true }).click();
  await expect(form.getByRole("status")).toHaveText("Clothing preferences saved.");
  let saved = await (await request.get(info.api + path, { headers: headers() })).json();
  expect(saved.preferences.find((r: any) => r.preference_type === "colours").weight).toBe(.123456789);
  expect(saved.preferences.find((r: any) => r.preference_type === "styles").weight).toBe(.765432109);
  expect(saved.preferences.find((r: any) => r.preference_type === "garment_categories").weight).toBeNull();
  await page.reload(); await expect(form.getByRole("button", { name: "White", exact: true })).toHaveAttribute("aria-pressed", "true");
  await expect(form.getByRole("button", { name: "Classic", exact: true })).toHaveAttribute("aria-pressed", "true");
  await form.getByText("Advanced preference importance (optional)", { exact: true }).click();
  const sliders = form.getByRole("slider"); await expect(sliders).toHaveCount(4);
  for (const slider of await sliders.all()) { await expect(slider).toHaveAttribute("step", "0.1"); await expect(slider).toHaveAttribute("aria-valuetext", /Ignored|Intermediate importance|Most important/); }
  const colourSlider = form.getByRole("slider", { name: "Colours importance", exact: true });
  await colourSlider.focus(); await page.keyboard.press("ArrowRight");
  await form.getByRole("button", { name: "Save changes", exact: true }).click(); await expect(form.getByRole("button", { name: "Save changes", exact: true })).toBeDisabled();
  saved = await (await request.get(info.api + path, { headers: headers() })).json();
  expect(saved.preferences.find((r: any) => r.preference_type === "colours").weight).toBe(.2);
  expect(saved.preferences.find((r: any) => r.preference_type === "styles").weight).toBe(.765432109);
  expect(saved.preferences.find((r: any) => r.preference_type === "garment_categories").weight).toBeNull();
  await form.getByRole("button", { name: "Reset to default", exact: true }).click();
  expect(await (await request.get(info.api + path, { headers: headers() })).json()).toEqual(saved);
  page.once("dialog", dialog => dialog.accept()); await form.getByRole("button", { name: "Cancel", exact: true }).click();
  await expect(colourSlider).toHaveValue("0.2");
  await form.getByRole("button", { name: "Reset to default", exact: true }).click(); await form.getByRole("button", { name: "Save changes", exact: true }).click();
  await expect(form.getByRole("button", { name: "Save changes", exact: true })).toBeDisabled();
  saved = await (await request.get(info.api + path, { headers: headers() })).json(); expect(saved.preferences.every((r: any) => r.weight === 1)).toBeTruthy();
  await form.getByRole("button", { name: "Clear all", exact: true }).click();
  expect(await (await request.get(info.api + path, { headers: headers() })).json()).toEqual(saved);
  page.once("dialog", dialog => dialog.dismiss()); await form.getByRole("button", { name: "Cancel", exact: true }).click();
  await expect(form.getByRole("button", { name: "Black", exact: true })).toHaveAttribute("aria-pressed", "false");
  page.once("dialog", dialog => dialog.accept()); await form.getByRole("button", { name: "Cancel", exact: true }).click();
  await expect(form.getByRole("button", { name: "Black", exact: true })).toHaveAttribute("aria-pressed", "true");
  await form.getByRole("button", { name: "Clear all", exact: true }).click(); await form.getByRole("button", { name: "Save changes", exact: true }).click();
  await expect(form.getByRole("button", { name: "Save changes", exact: true })).toBeDisabled();
  saved = await (await request.get(info.api + path, { headers: headers() })).json(); expect(saved.preferences).toEqual([]);
  expect(errors).toEqual([]);
});

test("failed saves retain draft; actual stale revisions recover explicitly", async ({ page, request }) => {
  const form = page.getByRole("form", { name: "Clothing preferences", exact: true });
  await form.getByRole("button", { name: "White", exact: true }).click();
  let calls = 0;
  await page.route("**/account/clothing-preferences", async route => {
    if (route.request().method() !== "PUT") { await route.continue(); return; }
    calls++; await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "Controlled save failure. Your edits are retained." }) });
  });
  await form.getByRole("button", { name: "Save changes", exact: true }).click();
  await expect(form.getByRole("alert")).toContainText("Controlled save failure");
  await expect(form.getByRole("button", { name: "White", exact: true })).toHaveAttribute("aria-pressed", "true"); expect(calls).toBe(1);
  await page.unroute("**/account/clothing-preferences");
  expect((await request.put(info.api + "/api/v1/account/preferences/styles", { headers: headers(), data: { preference_value: { values: ["classic"] }, weight: .3 } })).ok()).toBeTruthy();
  await form.getByRole("button", { name: "Save changes", exact: true }).click();
  await expect(form.getByRole("alert")).toContainText("changed");
  await form.getByRole("button", { name: "Reload latest information", exact: true }).click();
  await expect(form.getByRole("status")).toContainText("pending edits are retained");
  await expect(form.getByRole("button", { name: "White", exact: true })).toHaveAttribute("aria-pressed", "true");
  await form.getByRole("button", { name: "Save changes", exact: true }).click();
  await expect(form.getByRole("status")).toHaveText("Clothing preferences saved.");
  // Wearer details use the original independent revision protection.
  const detailsPath = `/api/v1/account/wardrobe-profiles/${info.profile}/details`;
  const view = await (await request.get(info.api + detailsPath, { headers: headers() })).json();
  expect((await request.put(info.api + detailsPath, { headers: headers(), data: { version: "wearer-profile-details-1.0.0", expected_revision: view.revision, gender_identity: null } })).ok()).toBeTruthy();
  const draftGender = view.gender_identity === "female" ? "male" : "female";
  const wearer = page.getByRole("form", { name: "Wearer information" }); await wearer.getByLabel("Gender (optional)").selectOption(draftGender);
  await wearer.getByRole("button", { name: "Save changes", exact: true }).click(); await expect(wearer.getByRole("alert")).toBeVisible();
  await wearer.getByRole("button", { name: "Reload latest information", exact: true }).click();
  await expect(wearer.getByLabel("Gender (optional)")).toHaveValue(draftGender);
  await wearer.getByRole("button", { name: "Save changes", exact: true }).click(); await expect(wearer.getByRole("status")).toHaveText("Wearer information saved.");
});

test("mobile keyboard, account save, unsaved switching and independent wearers", async ({ page, request }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const account = page.getByRole("form", { name: "Account information" });
  await expect(account.getByLabel("Email", { exact: true })).toHaveAttribute("readonly", "");
  await account.getByLabel("Display name", { exact: true }).fill("Updated profile"); await account.getByRole("button", { name: "Save changes", exact: true }).click();
  await expect(account.getByRole("button", { name: "Save changes", exact: true })).toBeDisabled();
  await expect(page.getByRole("status").filter({ hasText: "Profile updated." })).toBeVisible();
  const form = page.getByRole("form", { name: "Clothing preferences", exact: true });
  const white = form.getByRole("button", { name: "White", exact: true }); await white.focus(); await page.keyboard.press("Space"); await expect(white).toHaveAttribute("aria-pressed", "true");
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy();
  await page.getByRole("region", { name: "Wearer management and information", exact: true }).locator("summary").first().click(); await page.getByLabel("New wearer name", { exact: true }).fill("Separate wearer"); await page.getByRole("button", { name: "Add wearer", exact: true }).click();
  await expect(page.getByRole("status").filter({ hasText: "Separate wearer is ready." })).toBeVisible();
  const profiles = await (await request.get(info.api + "/api/v1/account/wardrobe-profiles", { headers: headers() })).json(); const other = profiles.find((p: any) => p.name === "Separate wearer");
  await page.getByRole("button", { name: "Open navigation menu", exact: true }).click();
  const select = page.getByRole("combobox", { name: "Select active wardrobe profile", exact: true }).filter({ visible: true });
  page.once("dialog", dialog => dialog.dismiss()); await select.selectOption(other.id);
  await expect(select).toHaveValue(info.profile);
  await page.getByRole("button", { name: "Close navigation menu", exact: true }).first().click();
  await expect(white).toHaveAttribute("aria-pressed", "true");
  page.once("dialog", dialog => dialog.accept()); await form.getByRole("button", { name: "Cancel", exact: true }).click();
  await page.getByRole("button", { name: "Open navigation menu", exact: true }).click(); await select.selectOption(other.id);
  await expect(page.getByText("Editing wearer: Separate wearer", { exact: true })).toBeVisible();
  await expect(form.getByRole("button", { name: "Black", exact: true })).toHaveAttribute("aria-pressed", "false");
  await form.getByRole("button", { name: "Black", exact: true }).click(); await form.getByRole("button", { name: "Save changes", exact: true }).click(); await expect(form.getByRole("status")).toHaveText("Clothing preferences saved.");
  const first = await (await request.get(info.api + path, { headers: headers() })).json(); expect(first.preferences.find((r: any) => r.preference_type === "colours").preference_value.values).toEqual(["black", "grey"]);
});
