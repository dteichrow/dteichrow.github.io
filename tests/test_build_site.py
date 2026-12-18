from __future__ import annotations

from collections import Counter
import json
import re
import shutil
from bs4 import BeautifulSoup
from pathlib import Path

from src import build_site
from src import site_pages


def test_homepage_curates_three_recent_essays_and_three_public_exhibits(monkeypatch):
    monkeypatch.setattr(
        site_pages,
        "render_post_card",
        lambda post, base_url, featured=False, eager=False: (
            f'<article data-post="{post["slug"]}"></article>'
        ),
    )
    monkeypatch.setattr(
        site_pages,
        "render_tool_card",
        lambda tool, base_url: f'<article data-tool="{tool["tool_id"]}"></article>',
    )
    posts = [{"slug": f"post-{index}"} for index in range(8)]
    tools = [
        {"tool_id": tool_id}
        for tool_id in [
            "histsearch",
            "american-epidemic-timeline",
            "pathogen-atlas",
            "maritime-disease-atlas",
            "revolutionary-war-atlas",
            "viking-health-atlas",
        ]
    ]

    page = BeautifulSoup(
        site_pages.render_home(posts, tools, {"stories": []}, "/"), "html.parser"
    )
    assert [item["data-post"] for item in page.select(".essays-grid article")] == [
        "post-1",
        "post-2",
        "post-3",
    ]
    assert {item["data-tool"] for item in page.select(".home-exhibit-grid article")} == {
        "american-epidemic-timeline",
        "pathogen-atlas",
        "viking-health-atlas",
    }


def test_transform_imported_html_rewrites_known_paths() -> None:
    html_text = """
    <html>
      <head></head>
      <body>
        <a href="./index.html">Home</a>
        <a href="./outbreaks.html">Outbreak terminal</a>
        <a href="../../outbreaks.html">Deep outbreak terminal</a>
        <a href="./watch.html">Watch</a>
        <a href="../reference/thing.html">Ref</a>
        <a href="../../reference/deep.html">Deep Ref</a>
        <a href="../../stories/deep-story.html">Deep Story</a>
        <a href="../atlas.html?pathogen=cholera">Atlas Query</a>
        <a href="../archive/index.html">Archive</a>
        <nav class="section-nav panel utility-panel"><div class="section-nav-links"><a href="#one">One</a></div></nav>
        <article class="site-card feature-card">
          <h3>Story</h3>
          <div class="meta-row"><span class="badge accent">56 item(s)</span><span class="badge">26 source(s)</span><span class="badge">Expanding coverage</span><span class="badge">Global / Maritime</span></div>
        </article>
        <script>fetch("../app_exports/manifest.json")</script>
        <script>const manifestPath = '../../app_exports/manifest.json';</script>
      </body>
    </html>
    """
    transformed = build_site.transform_imported_html(
        html_text, active="newsdesk", base_url="/"
    )
    assert 'href="/newsdesk/"' in transformed
    assert transformed.count('href="/newsdesk/outbreaks/"') == 2
    assert 'href="/newsdesk/watch/"' in transformed
    assert 'href="/reference/thing.html"' in transformed
    assert 'href="/reference/deep.html"' in transformed
    assert 'href="/stories/deep-story.html"' in transformed
    assert 'href="/atlases/pathogen/?pathogen=cholera"' in transformed
    assert 'href="/newsdesk/archive/"' in transformed
    assert 'fetch("/app_exports/manifest.json")' in transformed
    assert "const manifestPath = '/app_exports/manifest.json';" in transformed
    assert '<meta name="description"' in transformed
    assert "Edge of Epidemiology" in transformed
    navigation = BeautifulSoup(transformed, "html.parser").select_one('.eoe-shell-links')
    assert [a.get_text() for a in navigation.select('a')] == [
        'Essays', 'Writing', 'Exhibits', 'Newsdesk', 'About', 'Search'
    ]
    assert "The Edge of Epidemiology" in transformed
    assert "By Devin Teichrow" in transformed
    assert 'href="/opportunities/"' in transformed

    transformed_twice = build_site.transform_imported_html(
        transformed, active="newsdesk", base_url="/"
    )
    assert transformed_twice.count('class="eoe-shell-nav"') == 1
    assert transformed_twice.count('id="eoe-shell-import-style"') == 1
    assert transformed_twice.count('class="eoe-import-footer"') == 1
    assert "On this page" not in transformed
    assert "56 item(s)" not in transformed
    assert "26 source(s)" not in transformed
    assert "Expanding coverage" in transformed


def test_compact_newsdesk_landing_keeps_the_summary_and_links_to_full_sections():
    html_text = '''<html><body><main id="eoe-import-main">
      <section id="top"><h1>The Pathogen Dispatch</h1></section>
      <section id="source-health-notice">A source refresh is degraded.</section>
      <section id="lead-outbreak-files"><h2>Lead Outbreak Files</h2><p>Four files.</p></section>
      <section id="outbreak-terminal"><h2>Outbreak Terminal</h2><p>Ten cards.</p></section>
      <section id="what-changed-today"><h2>What Changed Today</h2><p>Eight cards.</p></section>
    </main></body></html>'''

    compacted = build_site.compact_newsdesk_landing(html_text, "/")
    page = BeautifulSoup(compacted, "html.parser")
    assert page.select_one("#top")
    assert page.select_one("#source-health-notice")
    assert page.select_one("#lead-outbreak-files")
    assert not page.select_one("#outbreak-terminal")
    assert not page.select_one("#what-changed-today")
    assert page.select_one('a[href="/newsdesk/outbreaks/"]')
    assert page.select_one('a[href="/newsdesk/watch/"]')


def test_import_epidossier_public_keeps_wrapped_newsdesk_pages(
    tmp_path, monkeypatch
) -> None:
    source_docs = tmp_path / "epi_docs"
    app_exports = source_docs / "app_exports"
    app_exports.mkdir(parents=True)
    latest = {
        "generated_at": "2026-05-27T10:50:00",
        "stories": [],
        "reference": [],
    }
    for name, payload in {
        "latest.json": latest,
        "atlas.json": {"atlas": []},
        "archive.json": {"items": []},
        "health.json": {"ok": True},
        "manifest.json": {"generated_at": latest["generated_at"]},
    }.items():
        (app_exports / name).write_text(json.dumps(payload))

    page_html = """
    <html>
      <head><title>Pathogen Dispatch</title></head>
      <body><main><a href="./index.html">Desk home</a></main></body>
    </html>
    """
    for filename in [
        "index.html",
        "latest.html",
        "outbreaks.html",
        "watch.html",
        "africa.html",
        "asia.html",
        "research.html",
        "official.html",
        "historical.html",
        "notebook.html",
    ]:
        (source_docs / filename).write_text(page_html)
    (source_docs / "latest.md").write_text("# Latest\n")
    (source_docs / "archive").mkdir()
    (source_docs / "archive" / "index.html").write_text(page_html)
    (source_docs / "stories").mkdir()
    (source_docs / "stories" / "story.html").write_text(page_html)
    (source_docs / "reference").mkdir()
    (source_docs / "reference" / "ref.html").write_text(page_html)

    monkeypatch.setattr(build_site, "resolve_epidossier_docs", lambda: source_docs)

    target_docs = tmp_path / "docs"
    result = build_site.import_epidossier_public(target_docs, "/")

    assert result["generated_at"] == "2026-05-27T10:50:00"
    for route in [
        target_docs / "newsdesk" / "index.html",
        target_docs / "newsdesk" / "latest.html",
    ]:
        text = route.read_text()
        assert "eoe-shell-nav" in text
        assert 'href="/"' in text
        assert 'href="/newsdesk/"' in text
        assert "window.location.replace" not in text
        assert 'http-equiv="refresh"' not in text


def test_render_post_page_deduplicates_overview_paragraphs() -> None:
    post = {
        "slug": "duplicate-overview",
        "title": "Duplicate overview",
        "date": "2026-05-19",
        "canonical_url": "https://theedgeofepidemiology.substack.com/p/duplicate-overview",
        "excerpt": "Same overview text.",
        "seo_description": "Same overview text.",
        "topics": [],
        "related_atlases": [],
    }

    page_text = build_site.render_post_page(
        post, atlases={}, posts=[post], base_url="/"
    )
    body = BeautifulSoup(page_text, "html.parser").body.get_text(" ", strip=True)
    assert body.count("Same overview text.") == 1
    assert "Read the full essay" in body
    assert "Archive note" not in body


def test_render_post_page_omits_legacy_study_cards() -> None:
    post = {
        "slug": "study-card-post",
        "title": "Study Card Post",
        "date": "2026-05-20",
        "canonical_url": "https://theedgeofepidemiology.substack.com/p/study-card-post",
        "excerpt": "A short essay about recall, evidence, and disease history.",
        "seo_description": "A short essay about recall, evidence, and disease history.",
        "topics": ["History", "Epidemiology"],
        "upstream_tags": ["Retention"],
        "primary_keyword": "study card epidemiology essay",
        "topic_cluster": "historical-epidemiology",
        "related_atlases": ["revolutionary-war-atlas"],
        "flashcards": [
            {
                "question": "Which option best completes the essay point about recall?",
                "choices": ["retrieval", "exposure", "confounding", "mortality"],
                "answer": "retrieval",
                "cue": "Multiple choice",
                "explanation": "It forces retrieval of a specific claim.",
            }
        ],
    }
    related_post = {
        "slug": "adjacent-essay",
        "title": "Adjacent Essay",
        "excerpt": "A neighboring essay.",
        "topic_cluster": "historical-epidemiology",
    }
    atlases = {
        "revolutionary-war-atlas": {
            "title": "Revolutionary War Disease Atlas",
            "public_route": "atlases/revolutionary-war/",
        }
    }

    page_text = build_site.render_post_page(
        post, atlases=atlases, posts=[post, related_post], base_url="/"
    )

    assert 'id="study-cards"' not in page_text
    assert '<li><a href="#study-cards">Study cards</a></li>' not in page_text
    assert "data-flashcard" not in page_text
    assert "Which option best completes the essay point about recall?" not in page_text
    assert "flashcard-options" not in page_text
    assert "Retain the essay" not in page_text


def test_render_post_page_does_not_make_metadata_flashcards() -> None:
    post = {
        "slug": "metadata-only-post",
        "title": "Metadata Only Post",
        "date": "2026-05-20",
        "canonical_url": "https://theedgeofepidemiology.substack.com/p/metadata-only-post",
        "excerpt": "A summary is not enough for study cards.",
        "topics": ["History", "Epidemiology"],
        "primary_keyword": "metadata only",
        "topic_cluster": "historical-epidemiology",
        "related_atlases": ["revolutionary-war-atlas"],
    }

    page_text = build_site.render_post_page(
        post, atlases={}, posts=[post], base_url="/"
    )

    assert 'id="study-cards"' not in page_text
    assert "data-flashcard" not in page_text
    assert "Retain the essay" not in page_text


def test_render_post_page_uses_local_body_when_available(tmp_path, monkeypatch) -> None:
    body_path = tmp_path / "content" / "post_bodies" / "local-body.html"
    body_path.parent.mkdir(parents=True)
    body_path.write_text(
        "<h2>Full local essay</h2><p>This paragraph came from the mirrored Substack body.</p>"
    )
    monkeypatch.setattr(build_site, "PROJECT_ROOT", tmp_path)

    post = {
        "slug": "local-body",
        "title": "Local Body",
        "date": "2026-05-20",
        "canonical_url": "https://theedgeofepidemiology.substack.com/p/local-body",
        "excerpt": "A summary.",
        "topics": ["History"],
        "topic_cluster": "historical-epidemiology",
        "related_atlases": [],
        "local_body_path": "content/post_bodies/local-body.html",
    }

    page_text = build_site.render_post_page(
        post, atlases={}, posts=[post], base_url="/"
    )

    assert '<article class="prose essay-body">' in page_text
    assert "Full local essay" in page_text
    assert "This paragraph came from the mirrored Substack body." in page_text
    assert "Originally published" in page_text
    assert ">The Edge of Epidemiology on Substack</a>" in page_text
    assert "Subscribe" in page_text
    assert "Archive note" not in page_text


def test_render_post_page_keeps_substack_fallback_without_local_body() -> None:
    post = {
        "slug": "no-local-body",
        "title": "No Local Body",
        "date": "2026-05-20",
        "canonical_url": "https://theedgeofepidemiology.substack.com/p/no-local-body",
        "excerpt": "A summary.",
        "topics": ["History"],
        "topic_cluster": "historical-epidemiology",
        "related_atlases": [],
        "local_body_path": "",
    }

    page_text = build_site.render_post_page(
        post, atlases={}, posts=[post], base_url="/"
    )

    assert '<article class="prose essay-body">' not in page_text
    assert "Read the full essay" in page_text
    assert "Archive note" not in page_text


def test_import_epidossier_public_imports_outbreak_terminal_routes(
    tmp_path, monkeypatch
) -> None:
    source_docs = tmp_path / "source_docs"
    docs_dir = tmp_path / "docs"
    (source_docs / "app_exports").mkdir(parents=True)
    (source_docs / "archive").mkdir(parents=True)
    (source_docs / "stories").mkdir(parents=True)
    (source_docs / "reference").mkdir(parents=True)
    (source_docs / "app_exports" / "latest.json").write_text(
        json.dumps(
            {"generated_at": "2026-05-19T00:00:00", "stories": [], "reference": []}
        )
    )
    (source_docs / "latest.md").write_text("# Latest")
    (source_docs / "archive" / "index.html").write_text(
        "<html><head></head><body>Archive</body></html>"
    )
    for name in [
        "latest",
        "index",
        "outbreaks",
        "watch",
        "africa",
        "asia",
        "research",
        "official",
        "historical",
        "notebook",
    ]:
        filename = f"{name}.html"
        if name == "latest":
            body = '<a href="./outbreaks.html">Outbreak terminal</a>'
        elif name == "outbreaks":
            body = '<h1>Outbreak Terminal</h1><a href="./index.html">Newsdesk home</a>'
        else:
            body = f"<h1>{name}</h1>"
        (source_docs / filename).write_text(
            f"<html><head></head><body>{body}</body></html>"
        )
    (source_docs / "stories" / "demo-story.html").write_text(
        '<html><head></head><body><a href="../outbreaks.html">Outbreak terminal</a></body></html>'
    )
    (source_docs / "reference" / "ebola-virus-disease.html").write_text(
        '<html><head></head><body><a href="../outbreaks.html">Outbreak terminal</a></body></html>'
    )

    monkeypatch.setattr(build_site, "resolve_epidossier_docs", lambda: source_docs)

    build_site.import_epidossier_public(docs_dir, "/")

    terminal_page = docs_dir / "newsdesk" / "outbreaks" / "index.html"
    legacy_terminal_page = docs_dir / "newsdesk" / "outbreaks.html"
    root_alias = docs_dir / "outbreaks.html"
    reference_page = docs_dir / "reference" / "ebola-virus-disease.html"
    legacy_reference_page = (
        docs_dir / "newsdesk" / "reference" / "ebola-virus-disease.html"
    )
    story_page = docs_dir / "stories" / "demo-story.html"
    legacy_story_page = docs_dir / "newsdesk" / "stories" / "demo-story.html"
    newsdesk_home = docs_dir / "newsdesk" / "index.html"
    newsdesk_latest = docs_dir / "newsdesk" / "latest.html"
    assert terminal_page.exists()
    assert legacy_terminal_page.exists()
    assert root_alias.exists()
    assert (docs_dir / "newsdesk" / "app_exports" / "latest.json").exists()
    assert "Outbreak Terminal" in terminal_page.read_text()
    assert 'http-equiv="refresh" content="0; url=/newsdesk/outbreaks/"' in legacy_terminal_page.read_text()
    assert 'href="/newsdesk/outbreaks/"' in reference_page.read_text()
    assert 'href="/newsdesk/outbreaks/"' in story_page.read_text()
    assert 'http-equiv="refresh" content="0; url=/reference/ebola-virus-disease.html"' in legacy_reference_page.read_text()
    assert 'http-equiv="refresh" content="0; url=/stories/demo-story.html"' in legacy_story_page.read_text()
    assert 'http-equiv="refresh" content="0; url=/newsdesk/outbreaks/"' in root_alias.read_text()
    assert 'href="/"' in newsdesk_home.read_text()
    assert 'href="/"' in newsdesk_latest.read_text()
    assert "window.location.replace" not in newsdesk_home.read_text()
    assert 'http-equiv="refresh"' not in newsdesk_latest.read_text()


def test_resolve_epidossier_docs_prefers_configured_docs_path(
    tmp_path, monkeypatch
) -> None:
    docs_path = tmp_path / "epi-docs"
    docs_path.mkdir()

    monkeypatch.setenv("EOE_EPI_DOSSIER_DOCS", str(docs_path))

    assert build_site.resolve_epidossier_docs() == docs_path


def test_resolve_epidossier_docs_rejects_missing_configured_docs_path(
    tmp_path, monkeypatch
) -> None:
    docs_path = tmp_path / "missing-docs"
    monkeypatch.setenv("EOE_EPI_DOSSIER_DOCS", str(docs_path))

    try:
        build_site.resolve_epidossier_docs()
    except FileNotFoundError as exc:
        assert "Configured epi-dossier docs path does not exist" in str(exc)
    else:
        raise AssertionError(
            "resolve_epidossier_docs should fail on a missing configured docs path"
        )


def test_build_site_writes_core_routes(tmp_path, monkeypatch) -> None:
    content_dir = tmp_path / "content"
    assets_dir = tmp_path / "assets"
    docs_dir = tmp_path / "docs"
    content_dir.mkdir()
    assets_dir.mkdir()
    (assets_dir / "site.css").write_text("body{}")
    (assets_dir / "site.js").write_text("console.log('ok');")
    (content_dir / "posts.yml").write_text(
        """
posts:
  - substack_id: 1
    slug: first-post
    title: First post
    date: 2026-05-10
    canonical_url: https://theedgeofepidemiology.substack.com/p/first-post
    excerpt: First excerpt
    cover_image: https://images.example/cover.jpg
    upstream_tags: [History]
    source_mode: substack_page
    site_visibility: public
    first_seen_at: 2026-05-10T00:00:00+00:00
    last_synced_at: 2026-05-10T00:00:00+00:00
    status: summary_only
    dek: ""
    topics: [History]
    series: []
    seo_title: First Local SEO Title
    seo_description: A local SEO description for the first test post that is specific enough to avoid generic metadata regressions.
    primary_keyword: first test epidemiology post
    topic_cluster: historical-epidemiology
    indexing_strategy: noindex_stub
    related_atlases: [revolutionary-war-atlas]
    related_reference_slugs: []
    related_story_ids: []
    search_excerpt: First excerpt
    local_body_path: ""
    hero_mode: cover
    notes: ""
  - substack_id: 2
    slug: removed-post
    title: Removed Post
    display_title: Removed Post
    canonical_url: https://theedgeofepidemiology.substack.com/p/removed-post
    date: 2026-05-09
    author: Devin Teichrow
    excerpt: This post was removed upstream.
    summary: This post was removed upstream.
    dek: ""
    topics: [History]
    series: []
    seo_title: Removed Post
    seo_description: A removed post should not remain in the public essay archive.
    primary_keyword: removed post
    topic_cluster: historical-epidemiology
    indexing_strategy: noindex_stub
    related_atlases: []
    related_reference_slugs: []
    related_story_ids: []
    search_excerpt: Removed excerpt
    local_body_path: ""
    hero_mode: cover
    notes: ""
  - substack_id: 3
    slug: legacy-visible-post
    title: Legacy Visible Post
    date: 2026-05-08
    canonical_url: https://theedgeofepidemiology.substack.com/p/legacy-visible-post
    excerpt: A synced post without a site_visibility field should remain public.
    upstream_tags: [History]
    source_mode: substack_archive_api
    status: summary_only
    indexing_strategy: noindex_stub
    topics: [History]
    topic_cluster: historical-epidemiology
    related_atlases: []
    related_reference_slugs: []
    related_story_ids: []
    search_excerpt: A synced post without a site_visibility field should remain public.
    local_body_path: ""
    hero_mode: cover
    notes: ""
"""
    )
    (content_dir / "atlases.yml").write_text(
        """
atlases:
  - atlas_id: revolutionary-war-atlas
    title: Revolutionary War Disease Atlas
    status_label: Curated section
    summary: Colonial and Revolutionary-era disease ecology.
    evidence_model: Historical synthesis
    public_route: atlases/revolutionary-war/
    launch_priority: next up
    keywords: [revolution]
    long_note: Built from related essays first.
  - atlas_id: maritime-disease-atlas
    title: Maritime Disease Atlas
    status_label: Live atlas
    summary: Sea routes and disease ecology.
    evidence_model: Curated scenarios
    public_route: atlases/maritime/
    launch_priority: flagship
    keywords: [maritime]
"""
    )

    monkeypatch.setattr(build_site, "CONTENT_DIR", content_dir)
    monkeypatch.setattr(build_site, "ASSETS_DIR", assets_dir)

    def fake_copy_static_assets(target_docs: Path) -> None:
        (target_docs / "assets").mkdir(parents=True, exist_ok=True)
        (target_docs / "assets" / "site.css").write_text("body{}")
        (target_docs / "assets" / "site.js").write_text("console.log('ok');")
        (target_docs / "assets" / "favicon.svg").write_text("<svg></svg>")
        (target_docs / ".nojekyll").write_text("")

    def fake_import_epidossier_public(target_docs: Path, base_url: str) -> dict:
        app_exports = target_docs / "app_exports"
        app_exports.mkdir(parents=True, exist_ok=True)
        latest = {
            "generated_at": "2026-05-10T00:00:00",
            "stories": [
                {
                    "display_title": "Demo story",
                    "latest_update_summary": "A major live file.",
                    "story_web_path": "stories/demo-story.html",
                    "status": "active_investigation",
                    "primary_region": "North America",
                    "country": "United States",
                }
            ],
            "reference": [
                {
                    "name": "Yellow fever",
                    "reference_web_path": "reference/yellow-fever.html",
                    "why_reporters_care": "A classic port-city disease.",
                    "categories": ["Vector-borne"],
                    "evidence_type": "reference",
                }
            ],
        }
        (app_exports / "latest.json").write_text(json.dumps(latest))
        (app_exports / "atlas.json").write_text(json.dumps({"atlas": []}))
        (app_exports / "manifest.json").write_text(
            json.dumps({"latest_run_id": "demo"})
        )
        (target_docs / "newsdesk").mkdir(parents=True, exist_ok=True)
        (target_docs / "newsdesk" / "index.html").write_text(
            "<html><body>Newsdesk</body></html>"
        )
        (target_docs / "notebook").mkdir(parents=True, exist_ok=True)
        (target_docs / "notebook" / "index.html").write_text(
            "<html><body>Notebook</body></html>"
        )
        (target_docs / "stories").mkdir(parents=True, exist_ok=True)
        (target_docs / "stories" / "demo-story.html").write_text(
            "<html><body>Story</body></html>"
        )
        (target_docs / "reference").mkdir(parents=True, exist_ok=True)
        (target_docs / "reference" / "yellow-fever.html").write_text(
            "<html><body>Ref</body></html>"
        )
        return latest

    def fake_import_external_pathogen(target_docs: Path, base_url: str) -> None:
        path = target_docs / "atlases" / "pathogen" / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("<html><body>Pathogen atlas</body></html>")

    def fake_import_external_maritime(target_docs: Path, base_url: str) -> None:
        path = target_docs / "atlases" / "maritime" / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("<html><body>Maritime</body></html>")

    def fake_import_external_viking(target_docs: Path, base_url: str) -> None:
        path = target_docs / "atlases" / "viking" / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("<html><body>Viking</body></html>")

    def fake_import_external_revolutionary_war_atlas(
        target_docs: Path, base_url: str
    ) -> None:
        path = target_docs / "atlases" / "revolutionary-war" / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("<html><body>Revolutionary War atlas</body></html>")

    monkeypatch.setattr(build_site, "copy_static_assets", fake_copy_static_assets)
    monkeypatch.setattr(
        build_site, "import_epidossier_public", fake_import_epidossier_public
    )
    monkeypatch.setattr(
        build_site, "import_external_pathogen", fake_import_external_pathogen
    )
    monkeypatch.setattr(
        build_site, "import_external_maritime", fake_import_external_maritime
    )
    monkeypatch.setattr(
        build_site, "import_external_viking", fake_import_external_viking
    )
    monkeypatch.setattr(
        build_site,
        "import_external_revolutionary_war_atlas",
        fake_import_external_revolutionary_war_atlas,
    )

    result = build_site.build_site(docs_dir=docs_dir, base_url="/")
    assert result["posts"] == 2
    assert result["all_posts"] == 3
    assert result["seo"]["html_pages"] >= 20
    assert result["seo"]["indexable_pages"] >= 10
    assert result["seo"]["noindex_pages"] >= 1
    assert (docs_dir / "index.html").exists()
    assert (docs_dir / "essays" / "first-post" / "index.html").exists()
    assert (docs_dir / "essays" / "legacy-visible-post" / "index.html").exists()
    assert not (docs_dir / "essays" / "removed-post").exists()
    assert (docs_dir / "topics" / "index.html").exists()
    assert (docs_dir / "topics" / "historical-epidemiology" / "index.html").exists()
    assert (docs_dir / "atlases" / "index.html").exists()
    revolutionary_text = (
        docs_dir / "atlases" / "revolutionary-war" / "index.html"
    ).read_text()
    assert "Revolutionary War atlas" in revolutionary_text
    assert (
        "Revolutionary War Disease Atlas | Edge of Epidemiology" in revolutionary_text
    )
    assert (docs_dir / "tools" / "histsearch" / "index.html").exists()
    assert (docs_dir / "historical" / "index.html").exists()
    assert (docs_dir / "opportunities" / "index.html").exists()
    assert (docs_dir / "hiring" / "index.html").exists()
    assert (docs_dir / "app_exports" / "posts.json").exists()
    search_index = json.loads(
        (docs_dir / "app_exports" / "search-index.json").read_text()
    )
    assert any(entry.get("url") == "/hiring/" for entry in search_index)
    posts_export = json.loads((docs_dir / "app_exports" / "posts.json").read_text())
    assert posts_export["count"] == 2
    assert posts_export["posts"][0]["slug"] == "first-post"
    assert {post["slug"] for post in posts_export["posts"]} == {
        "first-post",
        "legacy-visible-post",
    }
    assert "site_visibility" not in posts_export["posts"][0]
    assert "local_body_path" not in posts_export["posts"][0]
    assert "body_synced_at" not in posts_export["posts"][0]
    assert "body_source_url" not in posts_export["posts"][0]
    assert "body_source_mode" not in posts_export["posts"][0]
    assert "body_source_file" not in posts_export["posts"][0]
    assert "body_wordcount" not in posts_export["posts"][0]
    assert "flashcards" not in posts_export["posts"][0]
    assert not (docs_dir / "app_exports" / "essay-flashcards.json").exists()
    assert not (docs_dir / "CNAME").exists()
    assert (docs_dir / "robots.txt").exists()
    assert (docs_dir / "sitemap.xml").exists()
    home_text = (docs_dir / "index.html").read_text()
    assert "Devin Teichrow" in home_text
    assert (
        "Disease follows human arrangements"
        in BeautifulSoup(home_text, "html.parser").get_text()
    )
    assert '<h1 class="hero-title">' in home_text
    assert '<h1 class="site-brand">' not in home_text
    assert '<link rel="canonical" href="https://dteichrow.github.io/" />' in home_text
    assert (
        '<link rel="alternate" type="application/rss+xml" title="The Edge of Epidemiology RSS" href="https://theedgeofepidemiology.substack.com/feed" />'
        in home_text
    )
    assert (
        '<meta property="og:title" content="The Edge of Epidemiology | Devin Teichrow" />'
        in home_text
    )
    assert '<meta name="twitter:card" content="summary_large_image" />' in home_text
    assert '<script type="application/ld+json" data-eoe-seo>' in home_text
    assert "UCLA-trained epidemiologist and science writer" in home_text
    assert "UCLA-trained epidemiologist at UC Irvine" not in home_text
    assert "hero-notebook" not in home_text
    assert "opening-work" in home_text
    assert "The latest essay" in home_text
    assert "newsdesk-panel" in home_text
    assert '<h2>Exhibits</h2>' in home_text
    assert 'aria-label="Tracked topics"' in home_text
    assert "flagship-preview" in home_text
    assert "essay-card" in home_text
    assert "https://images.example/cover.jpg" not in home_text
    assert "The Pathogen Dispatch" in home_text
    assert "All essays" in home_text
    assert "All exhibits" in home_text
    assert 1 <= len(BeautifulSoup(home_text, "html.parser").select(".essays-grid article")) <= 3
    assert len(BeautifulSoup(home_text, "html.parser").select(".home-exhibit-grid article")) <= 3
    assert '<link rel="icon" type="image/svg+xml" href="/assets/favicon.svg">' in home_text
    assert (docs_dir / "assets" / "favicon.svg").is_file()
    assert 'href="/opportunities/"' in home_text
    essays_index = (docs_dir / "essays" / "index.html").read_text()
    assert "2 pieces from The Edge of Epidemiology" in essays_index
    assert "Legacy Visible Post" in essays_index
    assert "Removed Post" not in essays_index
    home_page = BeautifulSoup(home_text, "html.parser")
    assert not home_page.select('header a[href="/opportunities/"],main a[href="/opportunities/"]')
    assert home_page.select_one('footer a[href="/opportunities/"]').text == "Research inquiries"
    assert home_page.select_one('.hero-intro a[href="/about/"]')
    writing_text = (docs_dir / "writing" / "index.html").read_text()
    assert 'href="/hiring/"' in writing_text
    assert "Budget+range" not in writing_text
    assert "site-brand" in home_text
    assert "By Devin Teichrow" in home_text or "I’m Devin Teichrow" in home_text
    assert "Unified site" not in home_text
    assert "See projects and prices" not in home_text
    assert "site-header-inner" in home_text
    assert home_text.index('<header class="site-header">') < home_text.index(
        '<main class="page"'
    )
    essays_text = (docs_dir / "essays" / "index.html").read_text()
    assert "https://images.example/cover.jpg" not in essays_text
    about_text = (docs_dir / "about" / "index.html").read_text()
    about_soup = BeautifulSoup(about_text, "html.parser")
    assert about_soup.select_one("h1").get_text(strip=True) == "Devin Teichrow"
    portraits = about_soup.select(".about-introduction .about-josie img")
    assert [img["src"] for img in portraits] == [
        "/assets/about/josie-window.webp", "/assets/about/josie-nap.webp"
    ]
    assert all("Josie" in img["alt"] for img in portraits)
    for photo in portraits:
        assert "240w" in photo["srcset"] and "384w" in photo["srcset"]
        assert photo["src"] + " 768w" in photo["srcset"]
        assert photo["sizes"]
    assert about_soup.select_one('.about-bio a[href="/opportunities/"]')
    assert about_soup.select_one('.about-bio a[href="/hiring/"]')
    assert "University of California, Irvine" not in about_text
    assert "The Viking Herald, The Age of Exploration, and RealClearScience" in about_text
    assert about_soup.select_one('.about-bio a[href="/about/cv/"]')
    assert about_soup.select_one('.about-bio a[href="https://theedgeofepidemiology.substack.com"]')
    assert "diseases do not move only through bodies" not in about_text
    opportunities_text = (docs_dir / "opportunities" / "index.html").read_text()
    assert "history of disease" in opportunities_text
    assert "working in neurology at UC Irvine" not in opportunities_text
    services = BeautifulSoup(opportunities_text, "html.parser")
    assert len(services.select(".review-entry")) == 3
    assert services.h1.get_text() == "Research and writing"
    assert "Download the one-page guide" in opportunities_text
    assert "Domain direction" not in opportunities_text
    assert "DNS" not in services.get_text()
    assert "devinteichrow@gmail.com" in opportunities_text
    assert "commission a piece" in services.select_one("#commissions").get_text()
    assert "before I start" in opportunities_text
    assert len(services.select(".review-sample a")) == 3
    inquiries = [item for item in search_index if item["url"] == "/opportunities/"]
    assert len(inquiries) == 1
    assert inquiries[0]["title"] == services.h1.get_text()
    hiring_text = (docs_dir / "hiring" / "index.html").read_text()
    assert "Have a role in mind?" in hiring_text
    assert 'href="/writing/"' in hiring_text
    post_text = (docs_dir / "essays" / "first-post" / "index.html").read_text()
    assert "First Local SEO Title" in post_text
    assert '<meta name="robots" content="noindex,follow" />' not in post_text
    assert (
        '<link rel="canonical" href="https://dteichrow.github.io/essays/first-post/" />'
        in post_text
    )
    assert '<meta property="og:type" content="article" />' in post_text
    assert '"@type": "Article"' in post_text
    assert (
        '"isBasedOn": "https://theedgeofepidemiology.substack.com/p/first-post"'
        in post_text
    )
    assert "Read the full essay" in post_text
    assert 'id="study-cards"' not in post_text
    assert "data-flashcard" not in post_text
    assert "Retain the essay" not in post_text
    assert "Archive note" not in post_text
    assert "The full essay is available" in post_text
    topic_text = (
        docs_dir / "topics" / "historical-epidemiology" / "index.html"
    ).read_text()
    assert (
        '<link rel="canonical" href="https://dteichrow.github.io/topics/historical-epidemiology/" />'
        in topic_text
    )
    assert "First Local SEO Title" in topic_text
    robots_text = (docs_dir / "robots.txt").read_text()
    assert "Disallow: /app_exports/" in robots_text
    assert "Sitemap: https://dteichrow.github.io/sitemap.xml" in robots_text
    sitemap_text = (docs_dir / "sitemap.xml").read_text()
    assert "<loc>https://dteichrow.github.io/</loc>" in sitemap_text
    assert (
        "<loc>https://dteichrow.github.io/topics/historical-epidemiology/</loc>"
        in sitemap_text
    )
    assert "https://dteichrow.github.io/search/" not in sitemap_text
    assert "<loc>https://dteichrow.github.io/essays/first-post/</loc>" in sitemap_text

    indexable_titles = []
    for html_path in sorted(docs_dir.rglob("*.html")):
        page_text = html_path.read_text()
        assert '<link rel="canonical" href="' in page_text
        assert '<meta name="description" content="' in page_text
        assert '<meta property="og:title" content="' in page_text
        assert '<meta property="og:description" content="' in page_text
        assert '<meta property="og:url" content="' in page_text
        assert '<meta name="twitter:title" content="' in page_text
        assert '<meta name="twitter:description" content="' in page_text
        assert '<script type="application/ld+json" data-eoe-seo>' in page_text

        description_match = re.search(
            r'<meta name="description" content="([^"]+)"', page_text
        )
        assert description_match is not None
        assert description_match.group(1) not in build_site.GENERIC_DESCRIPTIONS

        title_match = re.search(r"<title>(.*?)</title>", page_text, flags=re.S)
        assert title_match is not None
        title = re.sub(r"\s+", " ", title_match.group(1)).strip()
        assert title

        route = build_site.route_for_html_path(html_path, docs_dir)
        url = build_site.public_url_for_route(route)
        if '<meta name="robots" content="noindex,follow" />' not in page_text:
            assert f"<loc>{url}</loc>" in sitemap_text
            indexable_titles.append(title)
        else:
            assert f"<loc>{url}</loc>" not in sitemap_text

    duplicate_titles = [
        title for title, count in Counter(indexable_titles).items() if count > 1
    ]
    assert duplicate_titles == []


def test_import_external_pathogen_writes_js_payload(tmp_path, monkeypatch) -> None:
    project_root = tmp_path / "project"
    src_root = project_root / "external" / "pathogen_atlas"
    docs_dir = tmp_path / "docs"
    src_root.mkdir(parents=True)
    (src_root / "index.html").write_text(
        "<html><head></head><body><main id='map'></main></body></html>"
    )
    (src_root / "extra_pathogens.json").write_text(json.dumps({"atlas": []}))
    (src_root / "core_geography_overrides.json").write_text(
        json.dumps(
            {
                "atlas": [
                    {
                        "slug": "yellow-fever",
                        "citations": [
                            {
                                "id": "official-geo-source",
                                "short_citation": "WHO. Yellow fever fixture.",
                                "url": "https://www.who.int/news-room/fact-sheets/detail/yellow-fever",
                                "claim_supported": "Should be merged into the imported core entry.",
                            }
                        ],
                        "geography_layers": [
                            {
                                "layer_id": "yellow-fever-fixture-zone",
                                "label": "Yellow fever fixture zone",
                                "layer_type": "endemic_zone",
                                "geometry_type": "world",
                                "confidence": "moderate",
                                "narrative": "Fixture geography layer.",
                                "citation_ids": ["official-geo-source"],
                            }
                        ],
                    }
                ]
            }
        )
    )
    (src_root / "catalog").mkdir()
    (src_root / "catalog" / "drafts.json").write_text(json.dumps({"drafts": []}))

    app_exports = docs_dir / "app_exports"
    app_exports.mkdir(parents=True)
    (app_exports / "atlas.json").write_text(
        json.dumps(
            {
                "generated_at": "2026-05-10T00:00:00",
                "atlas": [
                    {
                        "slug": "yellow-fever",
                        "name": "Yellow fever",
                        "status": "consensus",
                        "writing_state": "direct",
                        "reference_web_path": "reference/yellow-fever.html",
                        "related_stories": [
                            {
                                "display_title": "Demo story",
                                "story_web_path": "stories/demo-story.html",
                            }
                        ],
                        "citations": [
                            {
                                "id": "fake-doi",
                                "short_citation": "A fake DOI fixture.",
                                "url": "https://doi.org/10.1234/fake-fixture",
                                "claim_supported": "Should not be publicly linked.",
                            },
                            {
                                "id": "official-source",
                                "short_citation": "CDC. Yellow fever fixture.",
                                "url": "https://www.cdc.gov/yellow-fever/index.html",
                                "claim_supported": "Should remain publicly linked.",
                            },
                        ],
                        "variants": [
                            {
                                "slug": "urban-yellow-fever",
                                "name": "Urban yellow fever",
                                "status": "mixed",
                                "writing_state": "adjacent",
                                "reference_web_path": "reference/yellow-fever.html",
                                "related_stories": [
                                    {
                                        "display_title": "Variant story",
                                        "story_web_path": "stories/demo-story.html",
                                    }
                                ],
                            }
                        ],
                    }
                ],
            }
        )
    )

    monkeypatch.setattr(build_site, "PROJECT_ROOT", project_root)
    build_site.import_external_pathogen(docs_dir, "/")

    built_index = docs_dir / "atlases" / "pathogen" / "index.html"
    built_data = docs_dir / "atlases" / "pathogen" / "data" / "pathogen_atlas_data.js"
    source_data = src_root / "data" / "pathogen_atlas_data.js"
    assert built_index.exists()
    assert built_data.exists()
    assert not source_data.exists(), "Builds must not rewrite source data"
    assert not (docs_dir / "atlases" / "pathogen" / "catalog").exists()
    assert not (docs_dir / "atlases" / "pathogen" / "extra_pathogens.json").exists()
    index_text = built_index.read_text()
    assert "eoe-exhibit-nav" in index_text
    assert "The Edge of Epidemiology" in index_text
    assert 'href="../../index.html"' in index_text
    assert 'href="../../tools/index.html"' in index_text
    assert ">Exhibits</a>" in index_text
    data_text = built_data.read_text()
    assert 'window.PATHOGEN_ATLAS_BASE_URL = "/"' in data_text
    assert '"reference_href": "../../reference/yellow-fever.html"' in data_text
    assert '"story_href": "../../stories/demo-story.html"' in data_text
    assert '"slug": "urban-yellow-fever"' in data_text
    assert '"writing_state_label": "Adjacent writing"' in data_text
    assert "https://doi.org/10.1234/fake-fixture" not in data_text
    assert "DOI citations are withheld" in data_text
    assert "official-geo-source" in data_text
    assert "yellow-fever-fixture-zone" in data_text


def test_import_external_revolutionary_war_atlas_copies_bundle(
    tmp_path, monkeypatch
) -> None:
    project_root = tmp_path / "project"
    src_root = project_root / "external" / "revolutionary_war_atlas"
    docs_dir = tmp_path / "docs"
    src_root.mkdir(parents=True)
    (src_root / "index.html").write_text(
        "<html><body>Revolutionary War Battle & Disease Atlas</body></html>"
    )
    (src_root / "README.md").write_text(
        "# Revolutionary War Disease Atlas Source Backbone\n"
    )
    (src_root / "data").mkdir()
    (src_root / "data" / "revolutionary_war_youtube_video_plan.js").write_text(
        "window.PLAN = {};\n"
    )
    (src_root / "assets").mkdir()
    (src_root / "assets" / "fixture.txt").write_text("asset")

    shutil.copytree(
        build_site.PROJECT_ROOT / "data/exhibits", project_root / "data/exhibits"
    )
    monkeypatch.setattr(build_site, "PROJECT_ROOT", project_root)
    build_site.import_external_revolutionary_war_atlas(docs_dir, "/")

    dest_root = docs_dir / "atlases" / "revolutionary-war"
    assert "Revolutionary War Disease Atlas" in (dest_root / "index.html").read_text()
    assert (dest_root / "records.json").exists()
    assert (
        dest_root / "README.md"
    ).read_text() == "# Revolutionary War Disease Atlas Source Backbone\n"
    assert (
        dest_root / "data" / "revolutionary_war_youtube_video_plan.js"
    ).read_text() == "window.PLAN = {};\n"
    assert (dest_root / "assets" / "fixture.txt").read_text() == "asset"


def test_import_external_histsearch_copies_bundle(tmp_path, monkeypatch) -> None:
    project_root = tmp_path / "project"
    src_root = project_root / "external" / "histsearch"
    docs_dir = tmp_path / "docs"
    src_root.mkdir(parents=True)
    (src_root / "index.html").write_text("<html><body>Histsearch</body></html>")

    shutil.copytree(
        build_site.PROJECT_ROOT / "data/exhibits", project_root / "data/exhibits"
    )
    monkeypatch.setattr(build_site, "PROJECT_ROOT", project_root)
    build_site.import_external_histsearch(docs_dir, "/")

    dest_root = docs_dir / "tools" / "histsearch"
    assert "Curated dossier" in (dest_root / "index.html").read_text()
    assert len(list((dest_root / "downloads").glob("*.json"))) == 3
    assert "localhost" not in (dest_root / "index.html").read_text()


def test_pathogen_atlas_filters_do_not_fallback_to_all_entries() -> None:
    atlas_html = (
        (
            build_site.PROJECT_ROOT / "external" / "pathogen_atlas" / "index.html"
        ).read_text()
        + (build_site.PROJECT_ROOT / "assets/exhibits/pathogen.js").read_text()
        + (build_site.PROJECT_ROOT / "assets/exhibits/pathogen.css").read_text()
    )
    assert "return scoped.length ? scoped : ATLAS_ENTRIES" not in atlas_html
    assert "function renderTypeSelectOptions()" in atlas_html
    assert "No diseases match selected filters" in atlas_html


def test_maritime_atlas_has_video_mode_contract() -> None:
    atlas_html = (
        (
            build_site.PROJECT_ROOT
            / "external"
            / "maritime_disease_atlas"
            / "index.html"
        ).read_text()
        + (build_site.PROJECT_ROOT / "assets/exhibits/maritime.js").read_text()
        + (build_site.PROJECT_ROOT / "assets/exhibits/maritime.css").read_text()
    )
    assert 'id="cinema-backdrop"' in atlas_html
    assert "Guided Tour" in atlas_html
    assert "Presentation Mode" in atlas_html
    assert "Atmosphere Off" in atlas_html
    assert "Sources / Credits" in atlas_html
    assert "How to use this exhibit" in atlas_html
    assert "Vector / port" in atlas_html
    assert "Provisions" in atlas_html
    assert "Crowding" in atlas_html
    assert "Coercion / piracy" in atlas_html
    assert "function playTour()" in atlas_html
    assert 'queryFlag("video", "recording", "record")' in atlas_html
    assert "function setPresentationMode" in atlas_html
    assert ".recording-mode #eoe-atlas-overlay" in atlas_html
    assert "MARITIME_ATLAS_CONTROLS" in atlas_html
    assert "contextZoom" in atlas_html
    assert "CINEMA_REELS" in atlas_html
    assert "cinema-caption-credit" in atlas_html
    assert "pyle_pirate_captain.jpg" in atlas_html
    assert "blackbeard_capture_ferris.jpg" in atlas_html
    assert "pyle_henry_morgan_recruiting.jpg" in atlas_html
    assert "ann_bonny_mary_read.jpg" in atlas_html
    assert "cinemaSecondPresence" in atlas_html
    assert "cinemaPrimaryPresence" in atlas_html
    assert (
        ".recording-mode #cinema-backdrop.open.has-secondary #cinema-backdrop-image"
        in atlas_html
    )
    assert "route_pirate_network" in atlas_html
    assert 'id="video-pause-btn"' in atlas_html
    assert 'id="sound-btn"' in atlas_html
    assert 'id="video-sound-btn"' in atlas_html
    assert 'id="sources-drawer"' in atlas_html
    assert 'id="story-evidence"' in atlas_html
    assert "function evidenceHtml" in atlas_html
    assert "SOURCE_CATALOG" in atlas_html
    assert "buildSourceCatalog" in atlas_html
    assert "renderSourceCatalog" in atlas_html
    assert "stepHoldMs" in atlas_html
    assert "bindPauseControl" in atlas_html
    assert "createSoundDesign" in atlas_html
    assert "soundProfileForStep" in atlas_html
    assert "setSoundEnabled" in atlas_html
    assert 'queryFlag("sound", "audio")' in atlas_html
    assert "soundStatus" in atlas_html
    assert "dataset.soundScene" in atlas_html
    assert "dataset.soundState" in atlas_html
    assert "tonalOscillators: 0" in atlas_html
    assert "createOscillator" not in atlas_html
    assert "dampedOsc" not in atlas_html
    assert "pauseStepProgress" in atlas_html
    assert "animation-play-state: paused" in atlas_html
    assert "steerage_children_friedrich_der_grosse.jpg" in atlas_html
    assert "cook_at_galley_hatch.jpg" in atlas_html
    assert "sailors_drinking_tunbridge_waters.jpg" in atlas_html
    assert "barrels_on_savannah_docks_nara.jpg" in atlas_html
    assert "National Archives via Wikimedia Commons, public domain" in atlas_html
    assert "typhoid_prevention_1908.jpg" not in atlas_html
    assert (
        "secondary:"
        not in atlas_html.split("yellow_fever: [", 1)[1].split("malaria: [", 1)[0]
    )
    assert (
        "secondary:"
        not in atlas_html.split("ship_fever: [", 1)[1].split("flux: [", 1)[0]
    )
    assert (
        "secondary:" not in atlas_html.split("flux: [", 1)[1].split("typhoid: [", 1)[0]
    )
    assert (
        "secondary:"
        not in atlas_html.split("typhoid: [", 1)[1].split("smallpox: [", 1)[0]
    )


def test_maritime_atlas_public_exhibit_metadata_and_video_package() -> None:
    tools_text = (build_site.PROJECT_ROOT / "content" / "tools.yml").read_text()
    video_package = (
        build_site.PROJECT_ROOT
        / "notes"
        / "maritime-disease-atlas-youtube-guided-tour.md"
    ).read_text()
    assert "Open a ship cutaway" in tools_text
    assert "guided-tour and presentation modes" in tools_text
    assert (
        "archival sources"
        in (build_site.PROJECT_ROOT / "src" / "site_seo.py").read_text()
    )
    assert "Final narration: Devin" in video_package
    assert "AI voice: scratch timing only" in video_package
    assert "?youtube=1&scenario=<scenario_id>&pace=2.3" in video_package
    assert (
        "Yellow Fever, Malaria, Scurvy, Flux, Typhoid, Ship Fever, Smallpox, Measles, Wounds + Sepsis, Middle Passage, Pirate Ports"
        in video_package
    )


def test_pathogen_atlas_renders_geography_layers() -> None:
    atlas_html = (
        (
            build_site.PROJECT_ROOT / "external" / "pathogen_atlas" / "index.html"
        ).read_text()
        + (build_site.PROJECT_ROOT / "assets/exhibits/pathogen.js").read_text()
        + (build_site.PROJECT_ROOT / "assets/exhibits/pathogen.css").read_text()
    )
    assert "Geographic extent" in atlas_html
    assert "Geography interpretation" in atlas_html
    assert "Reviewed geography" in atlas_html
    assert "function drawGeographyLayer" in atlas_html
    assert "function ellipseLatLngs" in atlas_html
    assert "function geographyTypeColor" in atlas_html
    assert "geography_layers" in atlas_html
    assert "Endemic zone" in atlas_html
    assert "Reservoir ecology" in atlas_html


def test_pathogen_atlas_has_map_mode_and_search_controls() -> None:
    atlas_html = (
        (
            build_site.PROJECT_ROOT / "external" / "pathogen_atlas" / "index.html"
        ).read_text()
        + (build_site.PROJECT_ROOT / "assets/exhibits/pathogen.js").read_text()
        + (build_site.PROJECT_ROOT / "assets/exhibits/pathogen.css").read_text()
    )
    assert 'id="map-mode-select"' in atlas_html
    assert '<option value="routes">Routes</option>' in atlas_html
    assert '<option value="geography">Extent</option>' in atlas_html
    assert '<option value="evidence">Evidence</option>' in atlas_html
    assert 'id="pathogen-search"' in atlas_html
    assert 'id="filter-count"' in atlas_html
    assert "function mapModeLabel" in atlas_html
    assert "function normalizedSearchText" in atlas_html


def test_archived_story_placeholders_cover_stale_archive_links(tmp_path) -> None:
    docs_dir = tmp_path / "docs"
    archive_page = docs_dir / "newsdesk" / "2026" / "05" / "2026-05-08.html"
    archive_page.parent.mkdir(parents=True)
    archive_page.write_text(
        '<a href="/stories/story_abc123-tuberculosis-and-antimicrobial-resistance.html">Old story</a>'
    )

    build_site.ensure_archived_story_placeholders(docs_dir, "/")

    placeholder = (
        docs_dir
        / "stories"
        / "story_abc123-tuberculosis-and-antimicrobial-resistance.html"
    )
    assert placeholder.exists()
    text = placeholder.read_text()
    assert 'http-equiv="refresh" content="0; url=/newsdesk/archive/"' in text
    assert '<meta name="robots" content="noindex,follow" />' in text
    assert "Earlier Pathogen Dispatch coverage retained" not in text
