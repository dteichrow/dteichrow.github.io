from __future__ import annotations

from bs4 import BeautifulSoup

from src.build_site import live_newsdesk_redirect_html, render_archived_story_placeholder
from src.common import ASSETS_DIR
from src.site_cards import render_post_card
from src.site_images import ESSAY_COVERS, essay_cover_variants, render_image_credits
from src.site_pages import render_home, render_hiring_page, render_post_page, render_writing_page
from src.site_seo import seo_profile_for_route
from src.site_content import post_folio_meta


def test_writing_portfolio_links_published_work_and_labels_knock_la_as_scheduled():
    page = render_writing_page("/")

    assert "The Missing Evidence in the Case Against Food Stamps" in page
    assert "https://www.realclearscience.com/articles/2026/09/16/" in page
    assert "What did ordinary Norse people die from in the Viking Age?" in page
    assert "https://theageofexploration.com/slow-collapse-how-eurasian-diseases-devastated-the-americas/" in page
    assert "Knock LA" in page
    assert "Scheduled · September 29, 2026" in page
    assert "Forthcoming piece ↗" not in page


def test_homepage_has_a_direct_path_to_selected_writing():
    page = render_home([], [], {}, "/")

    assert 'href="/writing/"' in page
    assert "Writing elsewhere" in page
    assert "The Missing Evidence in the Case Against Food Stamps" in page


def test_curated_essay_covers_are_local_and_match_the_credit_and_reading_page():
    credits = BeautifulSoup(render_image_credits("/preview/"), "html.parser")
    for slug, cover in ESSAY_COVERS.items():
        post = {"slug": slug, "title": slug, "cover_image": "https://example.test/upstream.jpg"}
        card = BeautifulSoup(render_post_card(post, "/preview/"), "html.parser")
        assert card.figcaption.a["href"] == f"/preview/image-credits/#{slug}"
        assert cover["caption"] in card.figcaption.get_text()
        assert credits.find(id=slug).find("a", href=cover["record"])
        _, largest = essay_cover_variants(cover)[-1]
        assert (ASSETS_DIR.parent / largest).is_file()
        assert card.img["src"] == f"/preview/{largest}"
        reading_page = BeautifulSoup(render_post_page(post, {}, [], "/preview/", ""), "html.parser")
        assert reading_page.select_one(".reading-cover img")["src"] == card.img["src"]
        assert reading_page.select_one(".reading-cover a")["href"] == cover["record"]


def test_hiring_page_has_role_specific_summary_and_contact_path():
    page = render_hiring_page("/")

    assert "For hiring teams" in page
    assert "MSc training in epidemiology at UCLA" in page
    assert "Neurology research experience" in page
    assert 'href="mailto:devinteichrow@gmail.com?' in page
    assert 'href="/writing/"' in page


def test_linkedin_image_index_remains_noindex():
    profile = seo_profile_for_route(
        "assets/linkedin/recent-20/", "<title>LinkedIn Image Assets</title>", {}
    )

    assert profile["noindex"] is True


def test_essay_folio_labels_distinguish_site_mirrors_from_substack_reads():
    summary = {"date": "2026-09-16", "indexing_strategy": "summary_only"}
    mirrored = {"date": "2026-09-15", "status": "mirrored"}

    assert post_folio_meta(summary)[1] == "Read on Substack"
    assert post_folio_meta(mirrored)[1] == "Full essay"


def test_archived_newsdesk_story_links_forward_to_the_archive():
    page = render_archived_story_placeholder("202605250134.html", "/")

    assert 'http-equiv="refresh" content="0; url=/newsdesk/archive/"' in page
    assert '<meta name="robots" content="noindex,follow" />' in page
    assert "Earlier Pathogen Dispatch coverage retained" not in page


def test_legacy_newsdesk_redirect_is_noindex_and_canonicalizes_to_its_target():
    page = live_newsdesk_redirect_html(
        title="Old Newsdesk route", target_url="/newsdesk/africa/"
    )
    profile = seo_profile_for_route("newsdesk/africa.html", page, {})

    assert profile["noindex"] is True
    assert profile["url"] == "https://dteichrow.github.io/newsdesk/africa/"


def test_dated_newsdesk_archives_are_noindex_but_remain_self_canonical():
    page = "<html><head><title>Pathogen Dispatch</title></head><body></body></html>"
    profile = seo_profile_for_route("newsdesk/2026/06/2026-06-30.html", page, {})
    archive_profile = seo_profile_for_route("newsdesk/archive/", page, {})

    assert profile["noindex"] is True
    assert profile["url"] == "https://dteichrow.github.io/newsdesk/2026/06/2026-06-30.html"
    assert archive_profile["noindex"] is False


def test_legacy_newsdesk_redirect_is_noindex_and_canonicalizes_to_its_target():
    page = live_newsdesk_redirect_html(
        title="Old Newsdesk route", target_url="/newsdesk/africa/"
    )
    profile = seo_profile_for_route("newsdesk/africa.html", page, {})

    assert profile["noindex"] is True
    assert profile["url"] == "https://dteichrow.github.io/newsdesk/africa/"
