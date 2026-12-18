# Edge Site Operations

This repository owns the final GitHub Pages artifact. Edit source records and renderers, then rebuild `docs/`.

## Source ownership

| Source | Responsibility |
|---|---|
| `content/posts.yml`, `content/post_bodies/` | Essay metadata, curated introductions and relationships, available full text |
| `content/writing.yml` | Curated external bylines and publication status; omit an article URL until it is public |
| `content/cv.json`, `src/site_cv.py` | Public CV content, accessible HTML, and matching selectable-text PDF |
| `content/services.json` | Research and writing services, scope, prices, examples, and inquiry prompts |
| `content/tools.yml`, `content/atlases.yml` | Exhibit discovery metadata and preserved routes |
| `data/exhibits/` | Reviewed Viking and Revolutionary records, Histsearch dossiers and provenance |
| `external/american_epidemic_timeline/data/` | Timeline events, evidence, images, uncertainty |
| `external/pathogen_atlas/source_backed_profiles.json` | Pathogen profiles and claim-specific citations |
| `external/maritime_disease_atlas/data/` | Maritime cases, mechanisms, routes and presentation material |
| `assets/exhibits/` | Shared navigation/styles/state, local cartography, exhibit behavior and optional ship modules |
| `src/site_pages.py`, `site_cards.py`, `site_shell.py` | Publication rendering |
| `src/site_content.py`, `site_seo.py` | Content normalization, canonical search destinations, SEO |
| `src/curated_exhibits.py`, `site_exhibits.py` | Static records and shared exhibit shell |
| `epi-dossier` upstream repository | Newsdesk collection, publication/discovery/retrieval dates, geography and public summaries |

## Install and build

Python 3.12+ and Node.js 22+ are used by CI. Local verification also ran on Python 3.14.

The shared artifact-validation job runs on **Ubuntu 24.04**, pinned explicitly in `.github/workflows/validate-artifact.yml`. Playwright is locked to version 1.55.0 and cannot install Chromium on Ubuntu 26.04. GitHub's migration of `ubuntu-latest` to 26.04 caused publishing to fail during dependency installation in November 2026. Review the runner image together with the browser dependencies when upgrading them, and verify the complete browser/performance gate before changing this pin. Both pull-request checks and production deployment use this shared job.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
pnpm install --frozen-lockfile
pnpm exec playwright install chromium
.venv/bin/python -m src.build_site --site-base-url /
.venv/bin/python -m http.server 8765 --bind 127.0.0.1 --directory docs
```

The public build command is unchanged. It uses `EOE_EPI_DOSSIER_DOCS` when configured, a sibling checkout when available, or a temporary clone of `dteichrow/epi-dossier`. The upstream `rebuild_public` renderer processes existing exports in an isolated temporary directory. It does not fetch reports, send email, or rewrite the original upstream checkout. Collection timestamps remain the original timestamps.

The research and writing page at /opportunities/ and the one-page referral PDF share this registry. Each entry supplies the heading, description, fee terms, and example for both versions. Keep the section IDs stable for links from earlier guides. Consultation and commissioned writing are quoted individually. About, Writing, and the publication footer link to inquiries. Regenerate the guide independently with `.venv/bin/python -m src.referral`. These files are intentionally public under `assets/referral/`.

## Required validation

```sh
.venv/bin/python scripts/repo_doctor.py --json
.venv/bin/python scripts/validate_tool_sources.py
.venv/bin/python scripts/smoke_test_tool_pages.py
.venv/bin/python -m pytest
pnpm test:browser
pnpm test:performance
.venv/bin/python scripts/validate_artifact.py --write-manifest
```

Playwright starts or reuses the local preview server. The performance command requires that server to be running. `CHROME_PATH` can select a Chrome executable; otherwise tests use Chrome on macOS when available, or Playwright Chromium. `TEST_BASE_URL` changes the URL used by tests.

Browser verification covers 390, 768, and 1440 pixel viewports, all six exhibit interactions, URL restoration, filters, resets, source access, keyboard focus, WCAG A/AA checks, lazy 3D loading, and WebGL/third-party failure. Reports and screenshots go to `output/playwright/`. Lighthouse uses a 390×844 mobile viewport, simulated 150 ms RTT, 1638.4 Kbps throughput, and 4× CPU slowdown. It requires score ≥90, LCP ≤2500 ms and CLS ≤0.1. Reports go to `output/lighthouse/`.

### Device checks

The regular Chromium gate also runs `tests/browser/devices.spec.js`. It opens the Timeline filters, comparison, and saved event, rotates the Pathogen popup, scrolls the Maritime sources, resets filtered cases, and checks the presentation toolbar in portrait and landscape. It rotates the open 3D ship at triple pixel density and checks that the canvas resizes, the decks stay separated, and the selected space stays open without browser errors. It checks the two record atlases and Histsearch with selections active. A 320×568 viewport catches narrow screens, 844×390 and 932×430 cover landscape, 820×1180 covers tablets, and 1280×720 covers short laptops.

Run this subset against the existing preview in the other two engines before shipping layout changes.

```sh
pnpm exec playwright install webkit firefox
TEST_BROWSER=webkit pnpm exec playwright test tests/browser/devices.spec.js --reporter=list
TEST_BROWSER=firefox pnpm exec playwright test tests/browser/devices.spec.js --reporter=list
```

Chromium injects a swipe using the Chrome DevTools Protocol. WebKit and Firefox skip this one check and run the tap, resize, and mouse-wheel checks. Firefox uses a touch-enabled viewport without mobile browser emulation. For a hardware spot check, scroll with one finger starting in the map, tap **Move map**, pan, then tap **Done moving** and scroll again. Try closing a citation while the phone is horizontal. In Maritime, use the station selector, pause, rotate, exit the presentation, and confirm that the illustrated cutaway works with WebGL disabled.

## Actual publishing triggers and gate

Substack sync downloads eligible public covers for the 12 newest essays, creates
WebP thumbnails capped at 768 pixels and 80 KiB, and stages them with the essay
manifest and mirrored bodies. An unchanged body keeps its sync timestamp. A response that
falls short of its reported length cannot replace a longer mirrored body or
turn an unverified fragment into a full-text mirror. A failed or unsupported download leaves an essay card readable
without an image. The home and archive cards only reference local thumbnails or
curated art, so a new essay cannot introduce a large external cover into either
page's critical rendering path. The Pages build uses the staged cache without
contacting Substack for cover images. To refresh locally, run
`python -m src.essay_cover_cache` before rebuilding the site.

- `substack_sync`: hourly at minute **27 UTC**, manual dispatch, and selected source pushes. It preserves the existing archive when discovery fails. Curated editorial summaries, captions and relationships survive synchronization.
- `archive_backfill`: manual archive refresh. Like incremental sync, it commits source records and any new thumbnails. The two workflows share a concurrency group so they cannot update the archive in parallel.
- `deploy_pages`: minutes **23 and 53 UTC** and manual dispatch. It does **not** run on push or `repository_dispatch`. An upstream dispatch alone is not a deployment guarantee.
- `quality_gate`: pull requests and main-branch changes to source, assets, data, tests and validation configuration.

Both deployment and quality checks call `validate-artifact.yml`. The deployment path builds once, validates sources and Python behavior, runs browser/accessibility/mobile tests and Lighthouse, records the artifact manifest, and only then uploads `docs/`. The deployment job requires this job to succeed and deploys its uploaded artifact without rebuilding. Pages runs are serialized. Failed checks leave production on its last successful deployment.

`docs/build-manifest.json` records the source commit and file hashes. Verification reports are retained as GitHub Actions artifacts for 30 days. Scheduled builds may import a later Newsdesk collection; each tested artifact records its own complete hashes.

Optional essay relationships (`related_posts`, `related_atlases`, and the other list fields) are normalized by `src/common.py` during merging and manifest loading/saving. New essays have an empty `related_posts` list; existing curated selections remain intact. Reading-page previews also normalize raw records. Keep `tests/test_post_relationships.py` in the quality gate: it exercises incremental discovery through rendering, because building only the committed manifest did not expose the September 2026 failure when the importer created `related_posts: null`.

## Evidence and fallback behavior

- Unknown publication dates remain unknown. HTTP modification time is a separate field; discovery and retrieval dates are separately named.
- Story country and region labels use the same underlying records. Multi-region coverage is explicit. Inferred coverage geography is not a geocoded case count.
- Unknown, missing, estimated, not-applicable, and zero counts have different displays.
- The four maps use bundled land geometry and locally served Leaflet. Static cited records remain readable when the map fails.
- The ship's SVG, labeled controls, mechanism descriptions, cases and citations remain usable without WebGL. No 3D payload is requested by ordinary pages.
- Motion starts through a visitor control. Existing explicit recording/presentation URLs remain available. Reduced-motion preferences disable visual animation.

### Exhibit evidence and navigation

The timeline comparison prompts refer to existing event IDs. Pathogen map popups use the associated claim's source IDs and dates. Maritime cutaway links use a case's existing scenario ID to open a static map station. Existing scenario and presentation links still run their guided sequence.

The Revolutionary War chronology uses the atlas's cited records and count statuses. The Viking comparison keeps Ribe's period counts from Tables 1 and 2 next to the combined denominator. Histsearch derives dossier totals from the individual source review statuses.

## Post-deployment verification and recovery

Check the successful deployment's commit and public build manifest, then visit the homepage, services, Newsdesk and all six exhibits at `https://dteichrow.github.io/`. The site uses the free GitHub Pages address. Keep the custom domain field empty in Pages settings. The builder uses `PUBLIC_SITE_ORIGIN` in `src/site_config.py` for canonical links, social previews, structured data, the sitemap, and links in downloadable documents. The release check rejects a CNAME file or references to the unregistered address. A future change requires ownership of the new domain, verification with GitHub, and DNS configuration.

Use `git revert` to undo a published source change, rerun validation, and manually dispatch `deploy_pages`. Do not bypass a failed artifact gate. Diagnose an upstream collection problem in `epi-dossier`; diagnose page rendering, search, CSS or delivery here.

## Working-tree policy

Use an isolated checkout when the user's working directory is dirty. Original local changes must remain intact. The tracked `docs/` snapshot supports repository browsing and local inspection. Substack workflows leave it alone. Pages rebuilds the current source and deploys the freshly validated workflow artifact. Private databases, credentials, outreach, scratch media, browser dependencies and reports remain untracked. Review `git diff --cached` before publishing.

The repository uses GitHub secret scanning and push protection. The shared validation workflow also uses a checksum-pinned Gitleaks release to scan the Git index and the built site. Both Substack workflows scan the staged source snapshot before committing. To check a staged change locally, run `bash scripts/check_secrets.sh --index`. Store credentials in the local environment or GitHub Actions secrets when a server-side workflow needs them. Anything placed in `docs/` or bundled into client-side JavaScript is public.

### Writing portfolio and legacy Newsdesk routes

`content/writing.yml` is the source for `/writing/` and the homepage's external-work preview. Keep article titles and URLs linked to the publisher; forthcoming entries have no article URL and must be labeled with the confirmed publication status/date. The About page links readers to this portfolio. Essay pages with only a synced summary remain previews that point to Substack; they are not full-text mirrors.

The role-search page at `/hiring/` is rendered from `src/site_pages.py`, registered in `src/build_site.py`, and linked from About and the writing portfolio. It summarizes relevant experience and uses the contact address in `content/services.json`; the general CV is public at `/about/cv/`, with a matching PDF at `/assets/cv/devin-teichrow-cv.pdf`. Tailored résumés can still be shared for a specific opening.

Essay mirrors contain full text when a complete local body is available and the author controls republication. Keep the Substack canonical URL and attribution for those mirrors. When an entry is summary-only, make the destination explicit and link readers to Substack for the full essay. Do not copy an external outlet's full article onto this site unless republication rights are clear.

Prefer the directory routes for Newsdesk sections, `/stories/<file>.html` for story files, and `/reference/<file>.html` for disease references. The build retains legacy `.html` and nested Newsdesk URLs as noindex redirects with canonical targets, preserving inbound links while avoiding duplicate indexed pages. Archived story links without a current story record forward to the Newsdesk archive.

The Newsdesk landing retains the live-edition notice, source-health disclosure, and lead outbreak files, then links to the full terminal, watch, notebook, research, reference, regional, atlas, and archive pages. Keep repeated dashboards on their dedicated routes rather than restoring every imported card wall to the landing page. The shared shell serves `assets/favicon.svg` as the site icon.


### Exhibit imagery and palette (September 8, 2026)

`src/site_images.py` renders exhibit covers, captions, and `/image-credits/` from `assets/exhibits/image-credits.json`. Update this registry together with local WebP files when changing an image; every entry requires a source record, creator, rights statement, and image hashes. The build does not fetch cover images. Keep original colours and the full image available on the credits page; adjust card crops through `position`, not by retouching the historical object.

The publication uses paper `#F6F1E4`, charcoal `#202127`, indigo `#414B82`, rust `#B84A3E`, gold `#B28B3E`, and neutral slate `#555561`. Exhibit categories also use plum and blue. Forest green and teal are retired, including their former dark backgrounds. `scripts/validate_artifact.py` checks generated styles and owned vector/script assets for the retired colour family. It does not inspect or recolour documentary photographs. The imported Newsdesk also refreshes archived embedded palettes upstream in `src/rebuild_public.py`.

Run the existing build and validation commands after edits. The browser suite includes cover loading, attribution navigation, whole-image credits, 390/768/1440px layouts, accessibility, and availability without collection servers. The image registry's paths, dimensions, rights fields, and hashes are covered by Python tests.

### Public CV and author portrait

Edit `content/cv.json` and rebuild using the standard command. `src/site_cv.py` generates the HTML and the three-page PDF from the same record. Update `updated` when reviewing the content; verify all pages after changes so the PDF has no sparse overflow page or missing role. Preserve preprint labels separately from journal publications. A PubMed record alone does not establish peer review.

The initial public edition uses `Devin_Teichrow_CV_Research_Clinical_Science_Communication_2026-09-06.docx` from the owner's active application materials. It preserves the experience, skills, education and communication entries; UCI duties are past tense, the obsolete current-employment date is removed, and public contact details are email and LinkedIn. Bibliographic corrections were checked on October 1, 2026 against DOI records: `10.1111/head.15016`, `10.1111/head.70113`, `10.1177/02601060261425472`, `10.1177/19485506211070674`, and `10.64898/2026.04.14.26350866`. The HeAD-US comparative-analysis paper is a published article; MIND remains a preprint. The shyness paper uses its actual author order. Keep private originals outside the public repository.

`assets/about/devin-teichrow.png` is the existing portrait identified by the Devin Teichrow heading on the [UCI Neuroinformatics Lab team page](https://faculty.sites.uci.edu/neuroinformatics/lab-members/), obtained at the owner's request. The [292×300 image](https://faculty.sites.uci.edu/neuroinformatics/files/2025/02/download-292x300.png) is hosted locally, unchanged; no generative edit or recolouring is applied. No open licence is asserted. The About page pairs two personal photos of Josie. Each image has 240, 384, and 768 pixel WebP variants with metadata removed. Provide sizes and srcset so mobile readers download only the resolution they need. Keep photo library originals and review sheets private.

Browser checks exercise the CV with JavaScript disabled, section links from the keyboard, PDF download, portrait loading, search discovery, and 390/768/1440-pixel layouts. About and CV are included in the accessibility and mobile performance gates. If another preview owns port 8765, use `TEST_PORT=8768 pnpm test:browser`; use the corresponding `TEST_BASE_URL` for the performance command.
