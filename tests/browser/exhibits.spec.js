import { test, expect } from "@playwright/test";
const routes = [
  "/",
  "/writing/",
  "/about/",
  "/about/cv/",
  "/hiring/",
  "/essays/project-sunshines-supply-of-human/",
  "/essays/medical-error-kills-251000-per-year/",
  "/opportunities/",
  "/tools/american-epidemic-timeline/",
  "/atlases/pathogen/",
  "/atlases/maritime/",
  "/atlases/viking/",
  "/atlases/revolutionary-war/",
  "/tools/histsearch/",
];
test.beforeEach(async ({ page }) => {
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.__errors = errors;
});
test.afterEach(async ({ page }) => expect(page.__errors).toEqual([]));
for (const width of [390, 768, 1440])
  for (const route of routes)
    test(`${width}px layout ${route}`, async ({ page, browserName }) => {
      await page.setViewportSize({ width, height: 1000 });
      await page.goto(route);
      await expect(page.locator("h1").first()).toBeVisible();
      expect(await page.evaluate(() => innerWidth)).toBe(width);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBeLessThanOrEqual(width);
      const nav = page.locator(".site-header,.eoe-exhibit-nav").first(),
        title = page.locator("h1").first();
      expect(
        (await nav.boundingBox()).y + (await nav.boundingBox()).height,
      ).toBeLessThanOrEqual((await title.boundingBox()).y + 1);
      // macOS WebKit defaults to Option-Tab for links.
      const linkKey = browserName === "webkit" && process.platform === "darwin"
        ? "Alt+Tab" : "Tab";
      await page.keyboard.press(linkKey);
      await expect(page.locator(".skip-link,.eoe-skip").first()).toBeFocused();
      await page.keyboard.press("Enter");
      expect(
        await page.evaluate(
          () => getComputedStyle(document.activeElement).outlineStyle,
        ),
      ).not.toBe("none");
      await page
        .locator(".essay-card-media img,.atlas-card-visual img")
        .evaluateAll(async (images) => {
          images.forEach((image) => (image.loading = "eager"));
          await Promise.race([
            Promise.allSettled(images.map((image) => image.decode())),
            new Promise((resolve) => setTimeout(resolve, 5000)),
          ]);
        });
      await page.screenshot({
        path: `output/playwright/after/${width}-${route.replaceAll("/", "-") || "home"}.png`,
        fullPage: true,
      });
    });
test("timeline guided paths, evidence, comparison, permalink and reset", async ({
  page,
}) => {
  await page.goto("/tools/american-epidemic-timeline/");
  for (const path of ["water", "military", "vaccination"]) {
    await page.locator(`[data-path=${path}]`).click();
    await expect(page).toHaveURL(new RegExp(`path=${path}`));
    expect(
      await page.locator("#timelineList .timeline-event").count(),
    ).toBeGreaterThan(0);
  }
  await page.locator("#searchInput").fill("zzzz-not-present");
  await expect(page.locator("#timelineList .timeline-event")).toHaveCount(0);
  await page.locator("#clearFilters").click();
  await expect(page.locator("#timelineList .timeline-event")).toHaveCount(45);
  await page.locator("#timelineList [data-open-event]").first().click();
  await expect(page.locator("#detailDrawer")).toHaveAttribute(
    "aria-hidden",
    "false",
  );
  await expect(page).toHaveURL(/event=/);
  expect(
    await page.locator('#drawerBody a[href^="https"]').count(),
  ).toBeGreaterThan(0);
  await page.reload();
  await expect(page.locator("#detailDrawer")).toHaveAttribute(
    "aria-hidden",
    "false",
  );
  await page.keyboard.press("Escape");
  await expect(page.locator("#detailDrawer")).toHaveAttribute(
    "aria-hidden",
    "true",
  );
  await page.locator("[data-mode=compare]").click();
  await page.locator("#compareA").selectOption({ index: 1 });
  await page.locator("#compareB").selectOption({ index: 3 });
  await expect(page.locator("#compareGrid")).toContainText("Denominator");
  await expect(page).toHaveURL(/compareB=/);
  await page.reload();
  await expect(page.locator("#compareView")).toBeVisible();
  await page.locator("[data-mode=table]").click();
  expect(await page.locator("#tableWrap tbody tr").count()).toBeGreaterThan(0);
});

test("timeline hero title and secondary actions remain legible over the archival collage", async ({ page }) => {
  await page.goto("/tools/american-epidemic-timeline/");
  await expect(page.locator("#pageTitle")).toHaveCSS("color", "rgb(255, 253, 247)");
  await expect(page.getByRole("button", { name: "Open ledger table" })).toHaveCSS(
    "color",
    "rgb(255, 253, 247)",
  );
});
test("pathogen stable profile, filters, evidence diagram and reset", async ({
  page,
}) => {
  await page.goto("/atlases/pathogen/");
  await expect(page.locator("#pause-btn")).toHaveText("Start rotation");
  const initial = await page.locator("#story-title").innerText();
  await page.waitForTimeout(700);
  await expect(page.locator("#story-title")).toHaveText(initial);
  await page.locator("#pathogen-select").selectOption({ index: 3 });
  const selected = await page.locator("#story-title").innerText();
  expect(selected).not.toBe(initial);
  await page.reload();
  await expect(page.locator("#story-title")).toHaveText(selected);
  await page.locator("#host-chain button").first().click();
  await page.locator(".chain-source").click();
  await expect(page.locator("#evidence-panel")).toHaveAttribute("open", "");
  expect(
    await page.locator('#evidence-panel a[href^="https"]').count(),
  ).toBeGreaterThan(0);
  await page.locator("#pathogen-search").fill("zzzz-not-present");
  await expect(page.locator("#filter-count")).toContainText("0");
  await page.locator("#reset-btn").click();
  await expect(page.locator("#pathogen-search")).toHaveValue("");
  await expect(page.locator("#story-title")).toHaveText(initial);
});
test("maritime optional 3D, separation, sources, permalink and reset", async ({
  page,
}) => {
  const requests = [];
  page.on("request", (r) => requests.push(r.url()));
  await page.goto("/atlases/maritime/");
  expect(requests.filter((u) => u.includes("/three/"))).toEqual([]);
  await page.locator("#ship-reveal>summary").click();
  await page.locator("[data-space=water]").click();
  await expect(page.locator("#ship-detail-title")).toHaveText("Water storage");
  await page.locator("#ship-cases summary").first().click();
  expect(
    await page.locator('#ship-cases a[href^="https"]').count(),
  ).toBeGreaterThan(0);
  await page.locator("#ship-3d-toggle").click();
  await expect(page.locator("#ship-3d-stage canvas")).toBeVisible();
  await expect(page.locator("#ship-svg")).toBeHidden();
  await page.locator("[data-explode]").click();
  await expect(page.locator("[data-separation]")).toHaveValue("100");
  await page.locator("[data-space=provisions]").click();
  await expect(page.locator("#ship-mechanism")).toContainText("vitamin C");
  await page.locator("#ship-reset").click();
  await expect(page.locator("[data-separation]")).toHaveValue("0");
  await expect(page.locator("[data-space=berths]")).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await page.locator("#ship-3d-toggle").click();
  await expect(page.locator("#ship-svg")).toBeVisible();
  await expect(page.locator("#ship-3d-stage")).toBeHidden();
  await page.locator("#module-condition-filter").selectOption({ index: 1 });
  await expect(page).toHaveURL(/module-condition-filter=/);
  await page.locator("#reset-btn").click();
  await expect(page.locator("#module-condition-filter")).toHaveValue("");
  await page.locator("#ship-3d-stage canvas").evaluate((canvas) => {
    canvas.dispatchEvent(new Event("webglcontextlost", { cancelable: true }));
  });
  await expect(page.locator("#ship-svg")).toBeVisible();
  await expect(page.locator("#ship-3d-toggle")).toBeDisabled();
  await page.locator("[data-space=water]").click();
  await expect(page.locator("#ship-detail-title")).toHaveText("Water storage");
});
test("ship survives unavailable WebGL and all external services", async ({
  page,
}) => {
  await page.route("**/*", (r) =>
    new URL(r.request().url()).hostname === "127.0.0.1"
      ? r.continue()
      : r.abort(),
  );
  await page.addInitScript(() => {
    const original = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (type, ...args) {
      return type.startsWith("webgl")
        ? null
        : original.call(this, type, ...args);
    };
  });
  await page.goto("/atlases/maritime/");
  await page.locator("#ship-reveal>summary").click();
  await page.locator("#ship-3d-toggle").click();
  await expect(page.locator("#ship-status")).toContainText(
    "illustrated cutaway",
  );
  await expect(page.locator("#ship-svg")).toBeVisible();
  await page.locator("[data-space=ventilation]").click();
  await expect(page.locator("#ship-mechanism")).toContainText("Air exchange");
  expect(
    await page.locator(".leaflet-overlay-pane path").count(),
  ).toBeGreaterThan(0);
});
for (const kind of ["viking", "revolutionary-war"])
  test(`${kind} cited records, filters, share and reset`, async ({ page }) => {
    await page.route("**/*", (r) =>
      new URL(r.request().url()).hostname === "127.0.0.1"
        ? r.continue()
        : r.abort(),
    );
    await page.goto(`/atlases/${kind}/`);
    await page.locator("#record-list button").nth(2).click();
    const title = await page.locator("#selected-title").innerText();
    await expect(page.locator("#selected-content")).toContainText(
      "Limits of interpretation",
    );
    expect(await page.locator("#selected-content a").count()).toBeGreaterThan(
      0,
    );
    await page.reload();
    await expect(page.locator("#selected-title")).toHaveText(title);
    await page.locator("#record-search").fill("zzzz-not-present");
    await expect(page.locator("#record-count")).toContainText("0 of");
    await page.locator("#record-reset").click();
    await expect(page.locator("#record-list button")).toHaveCount(6);
    if (kind === "viking") {
      await page.locator("#compare-sites").click();
      await expect(page.locator("#comparison")).toBeVisible();
      await expect(page.locator("#comparison")).toContainText("Ribe");
      await expect(page.locator("#comparison")).toContainText("Varnhem");
      await page.reload();
      await expect(page.locator("#comparison")).toBeVisible();
    } else {
      await expect(page.locator("#selected-content")).toContainText(
        "Disease deaths",
      );
      await expect(page.locator("#selected-content")).toContainText("Unknown");
      await page.locator("[data-chapter]").first().click();
      await expect(page).toHaveURL(/period=/);
    }
  });
test("Histsearch curated dossiers and valid downloads", async ({
  page,
  request,
}) => {
  await page.goto("/tools/histsearch/");
  await page.locator("#dossier-filter").selectOption("revolutionary-smallpox");
  await expect(page.locator("[data-dossier]:visible")).toHaveCount(1);
  await page.reload();
  await expect(page.locator("#dossier-filter")).toHaveValue(
    "revolutionary-smallpox",
  );
  await page.locator(".search-log:visible summary").click();
  await expect(page.locator(".search-log:visible")).toContainText(
    "Targeted web discovery",
  );
  await page.locator("#dossier-reset").click();
  await page.locator("#review-filter").selectOption("metadata");
  await expect(page.locator(".dossier-source:visible")).toHaveCount(2);
  await page.locator("#dossier-search").fill("zzzz-not-present");
  await expect(page.locator("#dossier-count")).toHaveText(
    "0 sources in 0 dossiers",
  );
  await page.locator("#dossier-reset").click();
  await expect(page.locator("[data-dossier]:visible")).toHaveCount(3);
  for (const slug of [
    "maritime-quarantine",
    "revolutionary-smallpox",
    "viking-paleodemography",
  ]) {
    const response = await request.get(
      `/tools/histsearch/downloads/${slug}.json`,
    );
    expect(response.ok()).toBeTruthy();
    const data = await response.json();
    expect(data.sources.length).toBeGreaterThan(0);
    expect(data.search_date).toBe("2026-09-08");
  }
});
test("ordinary pages never request 3D; service inquiry fields and prices agree", async ({
  page,
}) => {
  const requests = [];
  page.on("request", (r) => requests.push(r.url()));
  await page.goto("/opportunities/");
  const entries = page.locator(".review-entry");
  await expect(entries).toHaveCount(3);
  await expect(page.locator(".review-fee")).toHaveText([
    "Focused fact-checking starts at $150. More extensive historical investigations generally range from $500 to $1,500.",
    "Single-study reviews start at $175. Broader evidence reviews start at $400.",
    "Fees depend on the research and reporting involved.",
  ]);
  const prompts = [
    "Claim or passage:",
    "Study link and claim:",
    "Project, format, and scope:",
  ];
  for (const [index, prompt] of prompts.entries()) {
    const entry = entries.nth(index);
    const link = entry.locator('a[href^="mailto:"]');
    await expect(link).toHaveCount(1);
    const params = new URL(await link.getAttribute("href")).searchParams;
    expect(params.get("subject")).toContain(await entry.locator("h2").innerText());
    for (const field of [
      prompt, "Publication and audience:", "Existing sources:", "Deadline:", "Budget range:",
    ]) {
      expect(params.get("body")).toContain(field);
    }
  }
  expect(
    requests.filter((u) => u.includes("/three/") || u.includes("ship3d")),
  ).toEqual([]);
});

test("every pathogen has a named profile and source-bearing evidence", async ({
  page,
}) => {
  await page.goto("/atlases/pathogen/");
  const values = await page
    .locator("#pathogen-select option")
    .evaluateAll((nodes) => nodes.map((n) => n.value));
  expect(values.length).toBe(16);
  for (const value of values) {
    await page.locator("#pathogen-select").selectOption(value);
    await expect(page.locator("#story-title")).not.toBeEmpty();
    expect(
      await page.locator('#evidence-panel a[href^="https"]').count(),
    ).toBeGreaterThan(0);
    expect(await page.locator("#chain-note").innerText()).not.toContain(
      "[object Object]",
    );
  }
});

test("shareable ship and case views reopen without loading 3D", async ({
  page,
}) => {
  const requests = [];
  page.on("request", (r) => requests.push(r.url()));
  await page.goto("/atlases/maritime/?space=water");
  await expect(page.locator("#ship-reveal")).toHaveAttribute("open", "");
  await expect(page.locator("#ship-detail-title")).toHaveText("Water storage");
  expect(requests.filter((u) => u.includes("/three/"))).toEqual([]);
  await page.locator("[data-case-detail]").first().locator("summary").click();
  const selected = await page
    .locator("[data-case-detail][open]")
    .first()
    .getAttribute("data-case-detail");
  // The native details toggle event updates URL state in a later task.
  await expect
    .poll(() => new URL(page.url()).searchParams.get("case"))
    .toBe(selected);
  await page.reload();
  await expect(
    page.locator(`[data-case-detail="${selected}"]`),
  ).toHaveAttribute("open", "");
});

test("normal motion preference does not start exhibit playback", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/tools/american-epidemic-timeline/");
  await expect(page.locator("body")).toHaveClass(/no-motion/);
  await expect(page.locator("#motionToggle")).not.toBeChecked();
  await page.goto("/atlases/pathogen/");
  await expect(page.locator("#pause-btn")).toHaveText("Start rotation");
  await page.goto("/atlases/maritime/");
  await expect(page.locator("html")).not.toHaveClass(/scenario-playing/);
  await page.goto("/atlases/revolutionary-war/");
  await page.locator("#sequence-play").click();
  await expect(page.locator("#sequence-play")).toHaveText("Pause sequence");
  await page.locator("#record-reset").click();
  await expect(page.locator("#sequence-play")).toHaveText("Play sequence");
});

test("timeline modal traps keyboard focus and returns it to the opener", async ({
  page,
}) => {
  await page.goto("/tools/american-epidemic-timeline/");
  const open = page.locator("#timelineList [data-open-event]").first();
  await open.click();
  await expect(page.locator("#closeDrawer")).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  expect(
    await page.evaluate(() =>
      Boolean(document.activeElement.closest("#detailDrawer")),
    ),
  ).toBe(true);
  await page.keyboard.press("Tab");
  await expect(page.locator("#closeDrawer")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(open).toBeFocused();
});

test("presentation links remain functional", async ({ page }) => {
  await page.goto("/atlases/revolutionary-war/?recording=1");
  await expect(page.locator("body")).toHaveClass(/presentation-mode/);
  await page.locator("#sequence-next").click();
  await expect(page).toHaveURL(/event=siege-quebec/);
  await page.keyboard.press("Escape");
  await expect(page.locator("body")).not.toHaveClass(/presentation-mode/);
  await page.goto("/atlases/maritime/?video=1");
  await expect(page.locator("html")).toHaveClass(/recording-mode/);
  await page.evaluate(() => window.MARITIME_ATLAS_CONTROLS.resetAtlas());
  await expect(page.locator("#brand h1")).toBeVisible();
});

test("map exhibits give mobile readers a title and a way into the evidence", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 850 });
  for (const route of ["/atlases/pathogen/", "/atlases/maritime/"]) {
    await page.goto(route);
    const title = await page.locator("h1").boundingBox();
    const map = await page.locator("#map").boundingBox();
    expect(title.y + title.height).toBeLessThan(Math.min(map.y, 390));
    if (route === "/atlases/pathogen/") {
      const facets = page.locator(".pathogen-filters");
      await expect(facets.locator("#category-select")).toBeHidden();
      await facets.getByText("Filter pathogen profiles").click();
      await expect(facets.locator("#category-select")).toBeVisible();
    }
  }
  await page.getByRole("link", { name: /Explore the ship cutaway/ }).click();
  await expect(page.locator("#ship-reveal")).toHaveAttribute("open", "");
  await expect(page.locator("#ship-reveal > summary")).toBeFocused();
  await expect(page.locator("#ship-svg")).toBeVisible();

  for (const route of ["/atlases/viking/", "/atlases/revolutionary-war/"]) {
    await page.goto(route);
    await page.getByRole("link", { name: /Read the records and sources/ }).click();
    await expect(page).toHaveURL(/#complete-records$/);
    await expect(page.locator("#complete-records .archive-record").first()).toBeInViewport();
  }

  await page.goto("/tools/histsearch/");
  await page.getByRole("navigation", { name: "Browse dossiers" })
    .getByRole("link", { name: "Viking paleodemography" }).click();
  await expect(page.locator("#dossier-filter")).toHaveValue("viking-paleodemography");
  await expect(page.locator("#viking-paleodemography h2")).toBeInViewport();
});

test("guided comparisons for all three paths restore the chosen event pair", async ({ page }) => {
  await page.goto("/tools/american-epidemic-timeline/");
  for (const path of ["water", "military", "vaccination"]) {
    await page.locator(`[data-path="${path}"]`).click();
    const choices = page.locator("#guided-comparisons button");
    await expect(choices).toHaveCount(2);
    const first = await choices.first().getAttribute("data-compare-first");
    await choices.first().click();
    await expect(page.locator("#compareTitle")).toBeFocused();
    await expect(page.locator("#compareA")).toHaveValue(first);
    await page.reload();
    await expect(page.locator("#compareView")).toBeVisible();
    await expect(page.locator("#compareA")).toHaveValue(first);
  }
});

test("pathogen map marker opens a readable dated claim on mobile", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 850 });
  await page.goto("/atlases/pathogen/");
  await page.locator("#map-mode-select").selectOption("routes");
  await page.locator('#map [title="Viking Age northern Europe evidence"]').click();
  const popup = page.locator("#map .leaflet-popup");
  await expect(popup).toContainText(/600.1050/);
  await expect(popup).toContainText("Origin confidence");
  await expect(popup.locator(".popup-sources a").first()).toHaveAttribute("href", /https?:/);
  await expect.poll(async () => {
    const map = await page.locator("#map").boundingBox();
    const box = await popup.boundingBox();
    return Boolean(map && box && box.y >= map.y && box.y + box.height <= map.y + map.height);
  }).toBe(true);
});

test("cutaway case opens a static maritime map station", async ({ page }) => {
  await page.goto("/atlases/maritime/?space=provisions");
  const caseDetail = page.locator("#ship-cases details").filter({ hasText: /Scurvy/ }).first();
  await caseDetail.locator("summary").click();
  await caseDetail.getByRole("link", { name: /View map station/ }).click();
  await expect(page).toHaveURL(
    (url) => url.searchParams.get("station") === "scurvy" && url.hash === "#map",
  );
  await expect(page.locator("#story-title")).toContainText(/Scurvy/i);
  await expect(page.locator("#pause-btn")).toBeDisabled();
});

test("campaign chronology opens a cited event with separate death and casualty fields", async ({ page }) => {
  await page.goto("/atlases/revolutionary-war/");
  const chronology = page.locator("#campaign-chronology");
  await chronology.locator("summary").click();
  const link = chronology.getByRole("link", { name: /Valley Forge/ });
  const row = link.locator("xpath=ancestor::li");
  await expect(row.locator("dd")).toHaveText(["Estimated: 2,000", "Unknown", "Not applicable"]);
  await link.click();
  const record = page.locator("#record-valley-forge");
  await expect(record).toHaveAttribute("open", "");
  await expect(record.locator("summary")).toBeFocused();
});

test("Viking comparison distinguishes Ribe periods and Histsearch shows review totals", async ({ page }) => {
  await page.goto("/atlases/viking/");
  await page.locator("#compare-sites").click();
  const ribe = page.locator("#comparison article").filter({ has: page.getByRole("heading", { name: "Ribe", exact: true }) });
  await expect(ribe.locator(".sample-periods li")).toHaveCount(3);
  await expect(ribe.locator(".sample-periods li").first()).toContainText("51 adult skeletons");
  await expect(ribe).toContainText("943 adult skeletons");
  await page.goto("/tools/histsearch/");
  const summaries = page.getByRole("navigation", { name: "Browse dossiers" }).locator("small");
  await expect(summaries).toHaveCount(3);
  await expect(summaries.first()).toContainText(/\d+ reviewed · \d+ metadata only/);
});
