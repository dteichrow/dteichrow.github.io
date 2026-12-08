"""Serve essay cards with compact, locally hosted editorial thumbnails."""

from __future__ import annotations

import argparse
import hashlib
import html
import io
import tempfile
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from PIL import Image, ImageOps

from .common import ASSETS_DIR, USER_AGENT, link_for, load_posts_manifest
from .site_content import public_essay_posts

SUBSTACK_MEDIA_HOST = "substack-post-media.s3.amazonaws.com"
MAX_DOWNLOAD_BYTES = 12 * 1024 * 1024
MAX_THUMBNAIL_BYTES = 80 * 1024
THUMBNAIL_SIZE = 768


def asset_path(source: str) -> str:
    digest = hashlib.sha256(source.encode()).hexdigest()[:24]
    return f"essays/synced/{digest}.webp"


def cached_cover_tag(post, base_url, *, eager=False) -> str:
    source = post.get("cover_image")
    if not source:
        return ""
    relative = asset_path(source)
    try:
        with Image.open(ASSETS_DIR / relative) as image:
            if image.format != "WEBP":
                return ""
            width, height = image.size
    except OSError:
        return ""
    src = html.escape(link_for(base_url, f"assets/{relative}"))
    loading = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    return f'<img src="{src}" width="{width}" height="{height}" alt="" {loading} decoding="async">'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def cover_download_url(source: str) -> str:
    # Older records point at Substack's image proxy. Unwrap the encoded
    # original so the proxy cannot choose a different download destination.
    url = urlsplit(source)
    if (
        url.scheme == "https"
        and url.netloc.lower() == "substackcdn.com"
        and url.path.startswith("/image/fetch/")
        and not url.query
        and not url.fragment
    ):
        source = unquote(url.path.rsplit("/", 1)[-1])
        url = urlsplit(source)
    if (
        url.scheme != "https"
        or url.netloc.lower() != SUBSTACK_MEDIA_HOST
        or not url.path.startswith("/public/images/")
        or url.query
        or url.fragment
    ):
        raise ValueError("unsupported cover source")
    return source


def download_cover(source: str) -> bytes:
    request = Request(cover_download_url(source), headers={"User-Agent": USER_AGENT})
    with build_opener(NoRedirect).open(request, timeout=8) as response:
        data = response.read(MAX_DOWNLOAD_BYTES + 1)
    if len(data) > MAX_DOWNLOAD_BYTES:
        raise ValueError("cover download exceeds budget")
    return data


def encode_thumbnail(data: bytes) -> bytes:
    with Image.open(io.BytesIO(data), formats=("PNG", "JPEG", "WEBP", "GIF")) as original:
        if original.width * original.height > 24_000_000:
            raise ValueError("cover dimensions exceed budget")
        image = ImageOps.exif_transpose(original)
        image = image.convert("RGBA" if image.has_transparency_data else "RGB")
        for size in (THUMBNAIL_SIZE, 576, 432):
            image.thumbnail((size, size), Image.Resampling.LANCZOS)
            for quality in (78, 68, 58, 48):
                output = io.BytesIO()
                image.save(output, "WEBP", quality=quality, method=4)
                if output.tell() <= MAX_THUMBNAIL_BYTES:
                    return output.getvalue()
    raise ValueError("cover thumbnail exceeds budget")


def cache_cover(source: str) -> str:
    destination = ASSETS_DIR / asset_path(source)
    if destination.is_file():
        return "cached"
    try:
        thumbnail = encode_thumbnail(download_cover(source))
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete_on_close=False) as draft:
            draft.write(thumbnail)
            draft.flush()
            Path(draft.name).replace(destination)
    except (OSError, ValueError, SyntaxError, HTTPException, Image.DecompressionBombError):
        return "unavailable"
    return "added"


def main() -> None:
    from .site_images import ESSAY_COVERS, ESSAY_ILLUSTRATIONS

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=12, help="Number of newest essays to consider.")
    args = parser.parse_args()
    posts = public_essay_posts(load_posts_manifest())[: args.limit]
    pending = [
        (post["slug"], post["cover_image"])
        for post in posts
        if post.get("cover_image")
        and post["slug"] not in ESSAY_COVERS
        and post["slug"] not in ESSAY_ILLUSTRATIONS
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for (slug, _), result in zip(pending, pool.map(cache_cover, (url for _, url in pending))):
            print(f"Essay cover {slug}: {result}")


if __name__ == "__main__":
    main()
