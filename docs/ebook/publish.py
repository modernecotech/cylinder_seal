"""Build both public editions from the study and the monthly comparisons.

From the project root run python3 -B docs/ebook/publish.py.
Needs BeautifulSoup, markdown-it-py, CairoSVG and WeasyPrint with Liberation
and Noto Naskh Arabic fonts. The public books have no network dependencies.
"""

import argparse
import os
import re
from html import escape
from pathlib import Path
from urllib.parse import unquote

import cairosvg
from bs4 import BeautifulSoup
from markdown_it import MarkdownIt
from weasyprint import HTML

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / "national/output/book"
BOOKS = (
    "Cylinder_Seal_Iraq_Economic_Study.pdf",
    "Cylinder_Seal_Iraq_Transition_Handbook.pdf",
)
ONLINE = "https://github.com/modernecotech/cylinder_seal/blob/main/"
SEAL = "cylinder_seal_diagram.jpeg"
MD = MarkdownIt("commonmark").enable("table")


def chapters(text):
    """Read the two levels of underlined titles used by the public study."""
    pieces = re.split(r"^([^\n]+)\n(?:={3,}|-{3,})\n\n", text, flags=re.MULTILINE)
    result = dict(zip(pieces[1::2], (x.strip() for x in pieces[2::2]), strict=True))
    if pieces[0] or len(result) * 2 + 1 != len(pieces):
        raise ValueError("Unexpected preamble or duplicate title")
    return result


def slug(title):
    if title.startswith(("خلاصة", "دليل")):
        return "arabic-summary"
    return re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")


def national(study):
    group = "Introduction"
    parts = {
        "A better living standard": "Iraq and its people",
        "When oil income falls and work changes": "A sustainable transition",
        "Population and housing": "Iraq and its people",
        "Industry and national wealth": "Industry and trade",
        "Learning, care and culture": "Life, work and investment",
        "Seven investment choices": "Public decisions",
    }
    for i, (title, body) in enumerate(study.items()):
        group = parts.get(title, group)
        if not i:
            body = "\n\n".join(
                p
                for p in body.split("\n\n")
                if not (
                    p.startswith(
                        ("![", "**Read the complete books", "[When oil income falls")
                    )
                )
            )
        yield group, title, body, ("toc" if 2 <= i < 6 else "")


def cover(second):
    if second:
        heading = "The transition handbook"
        question = "How can Iraq protect livelihoods as oil income falls, the population grows and machines take on more work?"
        subtitle = "Decisions for households, employers, banks and public institutions"
        volume = "BOOK TWO   /   WORK, INCOME AND PUBLIC FINANCE"
    else:
        heading = "Cylinder Seal"
        question = "What could a more productive Iraq make possible for its people?"
        subtitle = "Living standards, investment, ownership and trade<br>Choices for the years to 2050"
        volume = "BOOK ONE   /   IRAQ’S NATIONAL ECONOMIC STUDY"
    intro = "the-transition-handbook" if second else "cylinder-seal"
    guide = "contents" if second else "guide-to-the-study"
    companion = "Read the national study" if second else "Read the transition handbook"
    return f"""<div class="front"><div class="ed">{volume}</div>
    <div class="name">{heading}</div><div class="ar" lang="ar">الختم الأسطواني</div>
    <div class="topic">{question}</div>
    <div class="line">{subtitle}</div>
    <div class="image"><img alt="A cylinder seal and its impression" src="{SEAL}"></div>
    <div class="links"><a href="#{intro}">Introduction</a> &nbsp; · &nbsp; <a href="#arabic-summary" lang="ar">العربية</a> &nbsp; · &nbsp; <a href="#{guide}">Contents</a> &nbsp; · &nbsp; <a href="{ONLINE}{BOOKS[not second]}">{companion}</a></div>
    <div class="end">CYLINDER SEAL &nbsp; / &nbsp; INDEPENDENT RESEARCH &nbsp; / &nbsp; DECEMBER 2026</div></div>"""


def render(pages, second=False):
    title = "THE TRANSITION HANDBOOK" if second else "NATIONAL ECONOMIC STUDY"
    styles = (HERE / "print.css").read_text().replace("BOOKTITLE", title)
    if second:
        styles += ".front{background:#522d22}.front .name{font-size:32pt}.front .topic{font-size:18pt}.front .line{font-size:12pt;color:#f4eddc}.front .image{width:108mm}"
    index = "contents" if second else "guide-to-the-study"
    body = []
    ids = {slug(t) for _, t, _, _ in pages}
    if len(ids) != len(pages):
        raise ValueError("Repeated chapter heading")
    for i, (part, t, source, style) in enumerate(pages, 1):
        items = BeautifulSoup(MD.render(source), "html.parser")
        for a in items.select("a"):
            ref = unquote(a["href"])
            if ref.startswith("#"):
                if ref.startswith("#خلاصة"):
                    ref = a["href"] = "#arabic-summary"
                if ref[1:] not in ids:
                    raise ValueError(f"Missing reference {ref}")
            elif not ref.startswith("https:"):
                if ref not in BOOKS and not (ROOT / ref).is_file():
                    raise ValueError(ref)
                a["href"] = ONLINE + ref
        for img in items.select("img"):
            path = ROOT / img["src"]
            if not path.is_file():
                raise FileNotFoundError(path)
            if path.suffix == ".svg":
                dest = CACHE / (path.stem + ".png")
                cairosvg.svg2png(url=str(path), write_to=str(dest), output_width=2400)
                img["src"] = dest.as_uri()
        if items.select("code,pre") or re.search(r"[#\x60;]", items.get_text()):
            raise ValueError(f"Review visible markup on {t}")
        if len(items.select("table:first-of-type thead th")) == 2:
            style += " has-two"
        direction = ""
        if i == 2:
            style += " arabic"
            direction = 'lang="ar" dir="rtl"'
        h = "The purpose of the study" if t == "Cylinder Seal" else t
        body.append(
            f'<section id="{slug(t)}" class="{style}" {direction}>'
            f'<div class="kicker"><a href="#{index}">{escape(part)} &nbsp; / &nbsp; {i:02}</a></div>'
            f"<h2>{escape(h)}</h2>{items}</section>"
        )
    html = (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        f"<title>Cylinder Seal · Iraq · {title.title()}</title>"
        f"<style>{styles}</style><body>{cover(second)}{''.join(body)}</body></html>"
    )
    book = HTML(string=html, base_url=ROOT.as_uri() + "/").render()
    # The named destinations must coincide with the pages in the contents.
    # Reject split chapters before replacing an existing published edition.
    if len(book.pages) != len(pages) + 1:
        for n, page in enumerate(book.pages, 1):
            print(n, *page.anchors, flush=True)
        raise ValueError(f"{len(book.pages)} pages for {len(pages)} chapters")
    for page, (_, name, _, _) in zip(book.pages[1:], pages, strict=True):
        if slug(name) not in page.anchors:
            raise ValueError(f"Incorrect pagination at {name}")
    out = ROOT / BOOKS[second]
    tmp = CACHE / out.name
    book.write_pdf(tmp, pdf_tags=True)
    tmp.replace(out)
    print(out.name, len(book.pages), "pages", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "volume", nargs="?", choices=["study", "handbook", "both"], default="both"
    )
    args = parser.parse_args()
    os.chdir(ROOT)
    CACHE.mkdir(parents=True, exist_ok=True)
    study = chapters((ROOT / "NATIONAL_RECORD.md").read_text())
    if args.volume in ("study", "both"):
        render(list(national(study)))
    if args.volume in ("handbook", "both"):
        from handbook import handbook

        entries = chapters((HERE / "Transition.md").read_text())
        render(handbook(study, entries), True)


if __name__ == "__main__":
    main()
