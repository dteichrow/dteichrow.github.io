"""Editorial inquiries and the shared source for the one-page guide."""

import html
import json
import re
from urllib.parse import quote, urlencode

from .common import CONTENT_DIR, link_for
from .site_images import ESSAY_COVERS, essay_cover_tag
from .site_shell import base_html

INQUIRY_TITLE = "Research and writing"
INQUIRY_DESCRIPTION = (
    "Historical research, fact-checking, and epidemiological review by Devin Teichrow. "
    "Ask about writing commissions or consultation on books, documentaries, and podcasts."
)


def load_services():
    return json.loads((CONTENT_DIR / "services.json").read_text())


def format_fee(text):
    """Emphasize just the dollar amounts in both HTML and ReportLab paragraphs."""
    return re.sub(r"\$[\d,]+(?: to \$[\d,]+)?", r"<b>\g<0></b>", html.escape(text))


def inquiry_url(name, contact, subject_prefix="Project inquiry", body=None):
    fields = {
        "subject": f"{subject_prefix}: {name}",
        "body": body or "Question or passage:\n\nAudience:\n\nExisting sources:\n\nDeadline:\n\nBudget range:\n",
    }
    return f"mailto:{contact}?" + urlencode(fields, quote_via=quote)


def render_opportunities_page(base_url):
    registry = load_services()
    contact = registry["contact"]
    esc = html.escape

    def href(path):
        return esc(link_for(base_url, path))

    rows = []
    for review in registry["packages"]:
        mail = inquiry_url(
            review["name"], contact,
            body=f"{review['prompt']}:\n\nPublication and audience:\n\nExisting sources:\n\nDeadline:\n\nBudget range:\n",
        )
        rows.append(f"""
        <article class="review-entry" id="{esc(review['id'])}">
          <div>
            <h2>{esc(review['name'])}</h2>
            <p>{esc(review['deliverable'])}</p>
            <p class="review-fee">{format_fee(review['price'])}</p>
            <a href="{esc(mail)}">{esc(review['action'])}</a>
          </div>
          <aside class="review-sample" aria-label="Example from my writing">
            <p>{esc(review['question'])}</p>
            <a href="{href(review['route'])}">{esc(review['example'])}</a>
          </aside>
        </article>""")

    cover = ESSAY_COVERS["who-counted-plague-deaths-in-late"]
    gate = essay_cover_tag(cover, base_url, sizes="(max-width: 700px) 90vw, 360px", eager=True)
    return base_html(
        title=f"{INQUIRY_TITLE} | Devin Teichrow",
        description=INQUIRY_DESCRIPTION,
        active="opportunities",
        base_url=base_url,
        body=f"""
        <div class="inquiries">
          <section class="inquiry-intro">
            <div>
              <p class="kicker">Devin Teichrow · Epidemiologist</p>
              <h1 class="hero-title">{INQUIRY_TITLE}</h1>
              <p class="hero-intro">{esc(registry["intro"])}</p>
              <p class="portfolio-links"><a href="mailto:{esc(contact)}">{esc(contact)}</a>
                <a href="{href("assets/referral/devin-teichrow-referral-packet.pdf")}" download>Download the one-page guide (PDF)</a></p>
            </div>
            <figure>
              {gate}
              <figcaption>{esc(cover["caption"])} <a href="{esc(cover["record"])}">NYPL</a></figcaption>
            </figure>
          </section>
{"".join(rows)}
          <section class="inquiry-close">
            <h2>Getting in touch</h2>
            <p>{esc(registry["scope"])}</p>
            <p class="portfolio-links"><a href="mailto:{esc(contact)}">{esc(contact)}</a></p>
          </section>
        </div>""",
    )
