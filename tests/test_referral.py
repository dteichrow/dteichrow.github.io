from bs4 import BeautifulSoup
from pypdf import PdfReader

from scripts.validate_artifact import check_public_addresses
from src.referral import build_referral
from src.site_seo import apply_seo_profile, seo_profile_for_route
from src.site_services import load_services


def test_portable_referral_html_canonicalizes_to_opportunities(tmp_path):
    build_referral(tmp_path)

    page = BeautifulSoup(
        (tmp_path / "devin-teichrow-referral-packet.html").read_text(), "html.parser"
    )
    assert page.select_one('meta[name="robots"][content="noindex,follow"]')
    assert page.select_one(
        'link[rel="canonical"][href="https://dteichrow.github.io/opportunities/"]'
    )

    profile = seo_profile_for_route(
        "assets/referral/devin-teichrow-referral-packet.html",
        str(page),
        {},
    )
    finalized = BeautifulSoup(apply_seo_profile(str(page), profile), "html.parser")
    assert finalized.select_one('meta[name="robots"][content="noindex,follow"]')
    assert finalized.select_one(
        'link[rel="canonical"][href="https://dteichrow.github.io/opportunities/"]'
    )


def test_referral_links_open_the_live_packages_and_examples(tmp_path):
    pdf = PdfReader(build_referral(tmp_path))
    assert len(pdf.pages) == 1
    text = " ".join(pdf.pages[0].extract_text().split())
    portable = BeautifulSoup(
        (tmp_path / "devin-teichrow-referral-packet.html").read_text(), "html.parser"
    )
    for review in load_services()["packages"]:
        entry = portable.find(id=review["id"]).get_text()
        for field in ("name", "deliverable", "price"):
            assert review[field] in entry
            assert review[field].replace("–", "-").replace("’", "'") in text
    assert "maintenance" not in text and "Auto Publications" not in text
    urls = [
        annotation.get_object()["/A"]["/URI"]
        for page in pdf.pages
        for annotation in page.get("/Annots", [])
    ]
    origin = "https://dteichrow.github.io/"
    assert origin + "opportunities/" in urls
    for package in load_services()["packages"]:
        assert origin + "opportunities/#" + package["id"] in urls
        assert origin + package["route"] in urls
    assert check_public_addresses(tmp_path) == []


def test_address_gate_rejects_stale_links_and_cname(tmp_path, monkeypatch):
    monkeypatch.setattr("src.site_seo.PUBLIC_SITE_ORIGIN", "https://devinteichrow.com")
    build_referral(tmp_path)
    (tmp_path / "CNAME").write_text("example.org")
    (tmp_path / "sitemap.xml").write_text("<loc>https://www.DevinTeichrow.com/</loc>")
    errors = check_public_addresses(tmp_path)
    for name in ["CNAME", "sitemap.xml", "referral-packet.pdf", "referral-packet.html"]:
        assert any(name in error for error in errors)
