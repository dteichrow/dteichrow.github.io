"""Editorial inquiries and the shared source for the one-page guide."""

import html
import json
from urllib.parse import quote, urlencode

from .common import CONTENT_DIR, link_for
from .site_images import ESSAY_COVERS, essay_cover_tag
from .site_shell import base_html

INQUIRY_TITLE = "Research and writing"
INQUIRY_DESCRIPTION = (
    "Commission an essay on the history of disease or ask Devin Teichrow to "
    "check a historical claim or review how a study is being interpreted."
)


def load_services():
    return json.loads((CONTENT_DIR / "services.json").read_text())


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

    def mail(name, **kwargs):
        return esc(inquiry_url(name, contact, **kwargs))

    rows = []
    for review in registry["packages"]:
        rows.append(f"""
        <article class="review-entry" id="{esc(review['id'])}">
          <div>
            <h2>{esc(review['name'])}</h2>
            <p class="review-fee">{esc(review['price'])}</p>
            <p>{esc(review['deliverable'])}</p>
            <a href="{mail(review['name'])}">Ask about {esc(review['name'].lower())}</a>
          </div>
          <aside class="review-sample" aria-label="Example from my writing">
            <p>{esc(review['question'])}</p>
            <a href="{href(review['route'])}">{esc(review['example'])}</a>
          </aside>
        </article>""")

    cover = ESSAY_COVERS["who-counted-plague-deaths-in-late"]
    gate = essay_cover_tag(cover, base_url, sizes="(max-width: 700px) 90vw, 360px", eager=True)
    commission = mail(
        "Writing commission",
        body="Story idea:\n\nPublication and audience:\n\nLength:\n\nDeadline:\n\nFee:\n",
    )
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
              <p>{esc(registry["commissions"])}</p>
              <p class="portfolio-links"><a href="{commission}">Commission a piece</a>
                <a href="{href("writing/")}">Selected writing</a></p>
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
            <p class="portfolio-links"><a href="mailto:{esc(contact)}">{esc(contact)}</a>
              <a href="{href("assets/referral/devin-teichrow-referral-packet.pdf")}" download>Download the one-page guide (PDF)</a></p>
          </section>
        </div>""",
    )
