"""Generate the public referral guide from the same registry as the services page."""

from pathlib import Path
import html
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
)
from .site_services import INQUIRY_TITLE, load_services
from .common import PROJECT_ROOT
from .site_seo import public_url_for_route

PAPER = colors.HexColor("#F6F1E4")
INK = colors.HexColor("#202127")
INDIGO = colors.HexColor("#414b82")


def build_referral(destination=None):
    destination = Path(destination or PROJECT_ROOT / "assets/referral")
    destination.mkdir(parents=True, exist_ok=True)
    from reportlab import rl_config

    rl_config.invariant = 1
    registry = load_services()
    packages = registry["packages"]
    contact = registry["contact"]
    opportunities = public_url_for_route("opportunities/")
    styles = {
        "title": ParagraphStyle(
            "title",
            fontName="Times-Roman",
            fontSize=33,
            leading=35,
            textColor=INK,
            spaceAfter=18,
        ),
        "h2": ParagraphStyle(
            "h2",
            fontName="Times-Roman",
            fontSize=20,
            leading=23,
            textColor=INK,
            spaceAfter=8,
        ),
        "body": ParagraphStyle(
            "body",
            fontName="Helvetica",
            fontSize=12,
            leading=17,
            textColor=INK,
            spaceAfter=9,
        ),
        "small": ParagraphStyle(
            "small",
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=INK,
            spaceAfter=6,
        ),
        "kicker": ParagraphStyle(
            "kicker",
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=14,
            textColor=INDIGO,
            spaceAfter=13,
        ),
    }

    def para(text, style="body"):
        return Paragraph(text, styles[style])

    def esc(text):
        return html.escape(text).replace("–", "-").replace("’", "'")

    def link(text, url):
        return (
            f'<a color="#414b82" href="{html.escape(url, quote=True)}">{esc(text)}</a>'
        )

    def page(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(PAPER)
        canvas.rect(0, 0, 612, 792, fill=1, stroke=0)
        canvas.setStrokeColor(INDIGO)
        canvas.line(44, 752, 568, 752)
        canvas.line(44, 42, 568, 42)
        canvas.setFillColor(INK)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(44, 27, "DEVIN TEICHROW / THE EDGE OF EPIDEMIOLOGY")
        canvas.drawRightString(568, 27, opportunities.removeprefix("https://"))
        canvas.linkURL(opportunities, (425, 22, 568, 38), relative=0)
        canvas.restoreState()

    flow = [
        para("DEVIN TEICHROW, MSc  /  EPIDEMIOLOGIST", "kicker"),
        para(esc(INQUIRY_TITLE), "title"),
        para(esc(registry["intro"])),
        para(esc(registry["commissions"])),
        para(link("Selected writing", public_url_for_route("writing/")), "small"),
    ]
    for review in packages:
        flow.extend([
            Spacer(1, 19),
            para(link(review["name"], opportunities + "#" + review["id"])
                 + "  " + esc(review["price"]), "h2"),
            para(esc(review["deliverable"])),
            para("From my writing &nbsp; " + link(
                review["example"], public_url_for_route(review["route"])
            ), "small"),
        ])
    flow.extend([
        Spacer(1, 19),
        para("Getting in touch", "h2"),
        para(esc(registry["scope"])),
        para(link(contact, "mailto:" + contact)),
    ])
    doc = SimpleDocTemplate(
        str(destination / "devin-teichrow-referral-packet.pdf"),
        pagesize=(612, 792),
        rightMargin=44,
        leftMargin=44,
        topMargin=57,
        bottomMargin=57,
        title=f"{INQUIRY_TITLE} | Devin Teichrow",
        author="Devin Teichrow",
    )
    doc.build(flow, onFirstPage=page, onLaterPages=page)
    from .site_services import render_opportunities_page

    from bs4 import BeautifulSoup

    portable = BeautifulSoup(render_opportunities_page("/"), "html.parser")
    # This portable HTML companion repeats the canonical services page. Keep
    # the stable referral URL usable while directing search engines to the
    # maintained, interactive source of truth.
    portable.head.append(
        portable.new_tag("meta", attrs={"name": "robots", "content": "noindex,follow"})
    )
    canonical = portable.new_tag(
        "link",
        attrs={"rel": "canonical", "href": opportunities},
    )
    portable.head.append(canonical)
    stylesheet = portable.select_one('link[rel="stylesheet"]')
    style = portable.new_tag("style")
    style.string = (PROJECT_ROOT / "assets/site.css").read_text()
    stylesheet.replace_with(style)
    # The portable guide is text-only and works offline.
    portable.select_one(".inquiry-intro figure").decompose()
    portable.select_one(".inquiry-intro")["style"] = "display:block;max-width:68ch"
    for script in portable.select("script"):
        script.decompose()
    for node in portable.select('[href^="/"]'):
        node["href"] = public_url_for_route(node["href"])
    (destination / "devin-teichrow-referral-packet.html").write_text(str(portable))

    return destination / "devin-teichrow-referral-packet.pdf"


if __name__ == "__main__":
    print(build_referral())
