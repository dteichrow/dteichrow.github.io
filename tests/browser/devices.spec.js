import { test, expect } from "@playwright/test";

const phone = { width: 320, height: 568 };
const widePhone = { width: 844, height: 390 };
const tablet = { width: 820, height: 1180 };
const laptop = { width: 1280, height: 720 };
const atlases = ["pathogen", "maritime", "revolutionary-war", "viking"];

async function fits(page, size) {
  await page.setViewportSize(size);
  await expect
    .poll(() =>
      page.evaluate(() => {
        const root = document.documentElement;
        return Math.max(innerWidth, root.scrollWidth);
      }),
    )
    .toBe(size.width);
}

async function inside(child, parent) {
  await expect
    .poll(async () => {
      const c = await child.boundingBox(),
        p = await parent.boundingBox();
      return Boolean(
        c &&
          p &&
          c.x >= p.x - 1 &&
          c.y >= p.y - 1 &&
          c.x + c.width <= p.x + p.width + 1 &&
          c.y + c.height <= p.y + p.height + 1,
      );
    })
    .toBe(true);
}

test.describe("small screens and rotation", () => {
  test.use({
    hasTouch: true,
    viewport: phone,
    isMobile: ({ browserName }, use) => use(browserName !== "firefox"),
  });
  test.beforeEach(async ({ page }) => {
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    page.errors = errors;
  });
  test.afterEach(async ({ page }) => expect(page.errors).toEqual([]));

  test("search fields and dropdowns are usable touch targets", async ({
    page,
  }) => {
    for (const route of [
      "/search/",
      "/tools/american-epidemic-timeline/",
      "/tools/histsearch/",
      ...atlases.map((name) => "/atlases/" + name + "/"),
    ]) {
      await page.goto(route);
      const filters = page.locator(
        ".pathogen-filters > summary, .advanced-filters > summary",
      );
      if (await filters.count()) await filters.first().tap();
      const sizes = await page
        .locator('input[type="search"]:visible, select:visible')
        .evaluateAll((els) =>
          els.map((el) => ({
            id: el.id,
            height: el.getBoundingClientRect().height,
            font: parseFloat(getComputedStyle(el).fontSize),
          })),
        );
      expect(sizes.length).toBeGreaterThan(0);
      expect(
        sizes.filter((field) => field.height < 44 || field.font < 16),
        route,
      ).toEqual([]);
      await fits(page, phone);
    }
  });

  test("open filters, a guided comparison and a shared Timeline record", async ({
    page,
  }) => {
    await page.goto("/tools/american-epidemic-timeline/");
    await page.locator(".advanced-filters summary").tap();
    await fits(page, phone);
    await page.locator("[data-path=water]").tap();
    await page.locator("#guided-comparisons button").first().tap();
    await expect(page.locator("#compareView")).toBeVisible();
    for (const size of [phone, tablet, widePhone]) await fits(page, size);
    await page.locator("[data-mode=timeline]").tap();
    await page.locator("#timelineList [data-open-event]").first().tap();
    await page.reload();
    await fits(page, phone);
    await page.locator("#closeDrawer").tap();
    await expect(page.locator("#detailDrawer")).toBeHidden();
  });

  test("Pathogen evidence and its close button stay inside the map", async ({
    page,
  }) => {
    await page.goto("/atlases/pathogen/");
    await page.locator("#map-mode-select").selectOption("routes");
    const map = page.locator("#map");
    await map.locator('[title="Viking Age northern Europe evidence"]').tap();
    const popup = map.locator(".leaflet-popup");
    await expect(popup.locator(".popup-sources a").first()).toHaveAttribute(
      "href",
      /https?:/,
    );
    for (const size of [phone, widePhone, phone]) {
      await fits(page, size);
      await inside(popup, map);
    }
    await popup.locator(".leaflet-popup-close-button").tap();
    await expect(popup).toHaveCount(0);
  });

  test("Maritime sources, reset, stations and presentation work in both orientations", async ({
    page,
  }) => {
    await page.goto("/atlases/maritime/");
    const drawer = page.locator("#sources-drawer");
    await page.locator("#sources-btn").tap();
    await expect(drawer).toHaveAttribute("aria-hidden", "false");
    expect(
      await drawer.evaluate((e) => e.scrollWidth - e.clientWidth),
    ).toBeLessThanOrEqual(1);
    await drawer.evaluate((e) => (e.scrollTop = e.scrollHeight));
    await expect(page.locator("#sources-close-btn")).toBeInViewport();
    await page.locator("#sources-close-btn").tap();
    const cases = page.locator("#module-list [data-case-detail]");
    const total = await cases.count();
    expect(total).toBeGreaterThan(0);
    await page.locator("#module-condition-filter").selectOption({ index: 1 });
    expect(await cases.count()).toBeLessThan(total);
    await fits(page, { width: 932, height: 430 });
    await page.locator("#reset-btn").tap();
    await expect(cases).toHaveCount(total);
    await page.locator(".scenario-btn[data-scenario=scurvy]").tap();
    await expect(page.locator("#map")).toBeInViewport();
    await page.locator("#station-pause").tap();
    const presentation = page.locator("#recording-btn");
    await presentation.tap();
    await expect(page.locator("#pause-btn")).toHaveText("Resume");
    for (const size of [phone, widePhone, tablet, laptop]) {
      await fits(page, size);
      await expect(presentation).toBeInViewport({ ratio: 1 });
      await expect(page.locator("#map")).toBeInViewport();
      const header = await page.locator("#chrome").boundingBox();
      const map = await page.locator("#map").boundingBox();
      expect(header.y + header.height).toBeLessThanOrEqual(map.y + 1);
    }
    await page.locator("#presentation-station").selectOption("reset");
    await expect(page.locator("#pause-btn")).toBeDisabled();
    await presentation.tap();
    await expect(page.locator("#brand h1")).toBeVisible();
    await expect(cases).toHaveCount(total);
  });

  test.describe("high-resolution ship cutaway", () => {
    test.use({ deviceScaleFactor: 3 });

    test("the separated decks resize after rotation without a resize loop", async ({
      page,
    }) => {
      const portrait = { width: 390, height: 664 };
      const landscape = { width: 750, height: 340 };
      await page.setViewportSize(portrait);
      await page.goto("/atlases/maritime/");
      await page.locator("[data-open-cutaway]").tap();
      await page.locator("#ship-3d-toggle").tap();
      const canvas = page.locator("#ship-3d-stage canvas");
      await expect(canvas).toBeVisible();
      await page.locator("[data-explode]").tap();
      await page.locator("[data-space=water]").tap();
      await page.locator("#ship-cases summary").first().tap();
      for (const size of [landscape, portrait, tablet, laptop, portrait]) {
        await fits(page, size);
        await expect
          .poll(() =>
            canvas.evaluate((el) => {
              const width = el.parentElement.clientWidth;
              return (
                width > 0 && el.width === width * Math.min(devicePixelRatio, 2)
              );
            }),
          )
          .toBe(true);
        await expect(page.locator("[data-separation]")).toHaveValue("100");
        await expect(page.locator("#ship-detail-title")).toHaveText(
          "Water storage",
        );
      }
      await page.locator("#ship-reset").tap();
      await expect(page.locator("[data-separation]")).toHaveValue("0");
    });
  });

  test("a selected site, campaign and dossier survive rotation", async ({
    page,
  }) => {
    for (const name of ["viking", "revolutionary-war"]) {
      await page.goto("/atlases/" + name + "/");
      const row = page.locator("#record-list button").nth(2);
      await row.tap();
      const title = await page.locator("#selected-title").innerText();
      await fits(page, widePhone);
      await expect(row).toHaveAttribute("aria-current", "true");
      await expect(page.locator("#selected-title")).toHaveText(title);
      await fits(page, phone);
      await page.locator("#record-reset").tap();
      await expect(page.locator("#record-list button")).toHaveCount(6);
    }
    await page.goto("/tools/histsearch/");
    await page.locator("#review-filter").selectOption("metadata");
    await page.locator(".search-log:visible summary").first().tap();
    await fits(page, tablet);
    await fits(page, phone);
    await expect(page.locator(".dossier-source:visible")).toHaveCount(2);
    await page.locator("#dossier-reset").tap();
    await expect(page.locator("[data-dossier]:visible")).toHaveCount(3);
  });

  test("a finger swipe over each map scrolls the page unless Move map is active", async ({
    page,
    browserName,
  }) => {
    test.skip(
      browserName !== "chromium",
      "Native swipe injection is only available over CDP",
    );
    await page.setViewportSize(widePhone);
    const client = await page.context().newCDPSession(page);
    for (const name of atlases) {
      await page.goto("/atlases/" + name + "/");
      const map = page.locator(".leaflet-container");
      const toggle = map.locator(".map-pan-toggle");
      await map.evaluate((el) => el.scrollIntoView({ block: "center" }));
      const box = await map.boundingBox();
      const x = Math.round(box.x + box.width * 0.38);
      const y = Math.round(box.y + box.height * 0.7);
      const start = await page.evaluate(() => scrollY);
      await client.send("Input.dispatchTouchEvent", {
        type: "touchStart",
        touchPoints: [{ x, y }],
      });
      for (let i = 1; i <= 8; i++)
        await client.send("Input.dispatchTouchEvent", {
          type: "touchMove",
          touchPoints: [{ x, y: y - 12 * i }],
        });
      await client.send("Input.dispatchTouchEvent", {
        type: "touchEnd",
        touchPoints: [],
      });
      await expect
        .poll(() => page.evaluate(() => scrollY))
        .toBeGreaterThan(start + 35);
      await toggle.tap();
      await expect(map).toHaveClass(/leaflet-touch-drag/);
      await toggle.tap();
      await expect(map).not.toHaveClass(/leaflet-touch-drag/);
    }
  });
});

test("short laptop windows allow wheel scrolling over maps", async ({
  page,
}) => {
  await page.setViewportSize(laptop);
  for (const name of atlases) {
    await page.goto("/atlases/" + name + "/");
    const map = page.locator(".leaflet-container");
    await map.evaluate((el) => el.scrollIntoView({ block: "center" }));
    const pos = await map.boundingBox(),
      y = await page.evaluate(() => scrollY);
    await page.mouse.move(pos.x + pos.width * 0.4, pos.y + pos.height * 0.6);
    await page.mouse.wheel(0, 180);
    await expect
      .poll(() => page.evaluate(() => scrollY))
      .toBeGreaterThan(y + 60);
    await fits(page, laptop);
  }
});
