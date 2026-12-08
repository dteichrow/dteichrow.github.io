import io
import random
from urllib.parse import quote

import pytest
from bs4 import BeautifulSoup
from PIL import Image

from src import essay_cover_cache
from src.site_cards import render_post_card


POST = {
    "slug": "new-essay",
    "title": "A new essay",
    "cover_image": "https://substack-post-media.s3.amazonaws.com/public/images/example.png",
}


def test_new_cover_is_small_local_and_reused(monkeypatch, tmp_path):
    monkeypatch.setattr(essay_cover_cache, "ASSETS_DIR", tmp_path)
    source = io.BytesIO()
    Image.new("RGB", (1920, 1080), "#a9a28a").save(source, "PNG")
    calls = []

    def download(url):
        calls.append(url)
        return source.getvalue()

    monkeypatch.setattr(essay_cover_cache, "download_cover", download)
    url = POST["cover_image"]
    assert essay_cover_cache.cache_cover(url) == "added"
    assert essay_cover_cache.cache_cover(url) == "cached"
    assert calls == [url]
    card = BeautifulSoup(render_post_card(POST, "/preview/", eager=True), "html.parser")
    image = card.select_one(".essay-card-media img")
    assert image["src"] == f"/preview/assets/{essay_cover_cache.asset_path(url)}"
    assert image["loading"] == "eager"
    assert image["fetchpriority"] == "high"
    assert (image["width"], image["height"]) == ("768", "432")
    assert (tmp_path / essay_cover_cache.asset_path(url)).stat().st_size <= 80 * 1024


def test_detailed_cover_can_shrink_to_fit_byte_budget():
    side = 768
    image = Image.frombytes("L", (side, side), random.Random(1).randbytes(side * side))
    source = io.BytesIO()
    image.save(source, "PNG")
    optimized = essay_cover_cache.encode_thumbnail(source.getvalue())
    assert len(optimized) <= 80 * 1024
    with Image.open(io.BytesIO(optimized)) as thumbnail:
        assert thumbnail.width < side


def test_failed_cover_fetch_keeps_essay_link_available_without_remote_image(monkeypatch, tmp_path):
    monkeypatch.setattr(essay_cover_cache, "ASSETS_DIR", tmp_path)

    def offline(_url):
        raise TimeoutError

    monkeypatch.setattr(essay_cover_cache, "download_cover", offline)
    assert essay_cover_cache.cache_cover(POST["cover_image"]) == "unavailable"
    card = BeautifulSoup(render_post_card(POST, "/", eager=True), "html.parser")
    assert card.select_one('h3 a[href="/essays/new-essay/"]')
    assert not card.select_one("img")


def test_external_and_signed_cover_urls_are_not_downloaded():
    wrapper = "https://substackcdn.com/image/fetch/f_auto/"
    assert essay_cover_cache.cover_download_url(
        wrapper + quote(POST["cover_image"], safe="")
    ) == POST["cover_image"]
    for url in (
        "https://example.test/public/images/cover.png",
        POST["cover_image"] + "?auth=example",
        wrapper + quote("https://example.test/private.png", safe=""),
    ):
        with pytest.raises(ValueError, match="unsupported cover source"):
            essay_cover_cache.download_cover(url)
