#!/usr/bin/env python3
"""
Build the concise HashCrypt project documentation PDF from Markdown.

Usage:
    python3 docs/build_pdf.py

Requirements:
    pip install markdown weasyprint

Produces docs/HashCrypt_Project_Documentation.pdf with a cover, a two-column
table of contents with page numbers, running headers/footers and print styling.
"""

from __future__ import annotations

import html as html_lib
import re
from pathlib import Path

import markdown
from weasyprint import HTML

BASE = Path(__file__).resolve().parent
SOURCE = BASE / "PROJECT_DOCUMENTATION.md"
OUTPUT = BASE / "HashCrypt_Project_Documentation.pdf"

COVER_MARKER = "<!-- /cover -->"
HEX_STRIP = ("·····▒▒ 8748a4cc a4669712 7220c1f1 329fa639 "
             "232c9a7a e8e0e3e7 8d9ec330 ▒▒·····")

COVER_HTML = f"""
<section class="cover">
  <div class="cover-rain">{HEX_STRIP}</div>
  <div class="cover-tag">TECHNICAL REPORT</div>
  <div class="cover-title">HASH<span>CRYPT</span></div>
  <div class="cover-rule"></div>
  <div class="cover-subtitle">
    Hash identification and password-auditing toolkit
  </div>
  <div class="cover-doc">Design, implementation and security posture</div>
  <div class="cover-meta">
    <div class="cover-row"><span>SOFTWARE</span><span>v2.1.0</span></div>
    <div class="cover-row"><span>REPOSITORY</span><span>MuadhElsayed/Hash-Cracker</span></div>
    <div class="cover-row"><span>REVISION</span><span>main · maintenance update</span></div>
    <div class="cover-row"><span>DATE</span><span>7 December 2026</span></div>
    <div class="cover-row"><span>PREPARED BY</span><span>Team E DEPI</span></div>
    <div class="cover-row"><span>TRACK</span><span>Vulnerability Analyst and Penetration Testing</span></div>
    <div class="cover-row"><span>SUPERVISOR</span><span>Mostafa Abdel Moneim Ali Shokran</span></div>
  </div>
  <div class="cover-foot">Team E DEPI · MIT Licence</div>
</section>
"""

CSS = """
@page {
  size: A4;
  margin: 18mm 16mm 16mm 16mm;
  @top-left {
    content: "HASHCRYPT · TECHNICAL REPORT";
    font-size: 7pt; color: #9a7b7b; font-family: "DejaVu Sans", sans-serif;
    letter-spacing: .8pt;
  }
  @top-right {
    content: "DEPI · Vulnerability Analyst and Penetration Testing";
    font-size: 7pt; color: #9a7b7b; font-family: "DejaVu Sans", sans-serif;
  }
  @bottom-left {
    content: "7 December 2026";
    font-size: 7pt; color: #9a7b7b; font-family: "DejaVu Sans", sans-serif;
  }
  @bottom-right {
    content: "Page " counter(page) " of " counter(pages);
    font-size: 7pt; color: #9a7b7b; font-family: "DejaVu Sans", sans-serif;
  }
}

@page:first {
  margin: 0;
  background: #0f0708;
  @top-left { content: none; }
  @top-right { content: none; }
  @bottom-left { content: none; }
  @bottom-right { content: none; }
}

html { font-size: 9.25pt; }

body {
  font-family: "DejaVu Sans", "Liberation Sans", Arial, sans-serif;
  font-size: 9.25pt;
  line-height: 1.43;
  color: #1f2937;
  margin: 0;
}

/* ------------------------------------------------------------------ cover */
.cover {
  height: 297mm;
  padding: 34mm 24mm 22mm 24mm;
  box-sizing: border-box;
  color: #f5e9e6;
  page-break-after: always;
  background:
    radial-gradient(120mm 70mm at 88% 4%, rgba(255,77,77,.25), transparent),
    radial-gradient(90mm 60mm at -8% 100%, rgba(255,122,69,.16), transparent),
    #0f0708;
}
.cover-rain {
  font-family: "DejaVu Sans Mono", monospace;
  font-size: 7.4pt;
  color: #7f1d1d;
  letter-spacing: .3pt;
  margin-bottom: 26mm;
}
.cover-tag {
  font-size: 8.6pt;
  letter-spacing: 3.2pt;
  color: #ff4d4d;
  font-weight: 700;
  margin-bottom: 6mm;
}
.cover-title {
  font-size: 51pt;
  line-height: 1;
  font-weight: 700;
  letter-spacing: 1.2pt;
  color: #ffffff;
  margin-bottom: 7mm;
}
.cover-title span { color: #ff4d4d; }
.cover-rule {
  width: 46mm;
  height: 3pt;
  background: linear-gradient(90deg, #b91c1c, #ff4d4d 60%, #ff7a45);
  margin-bottom: 8mm;
}
.cover-subtitle {
  font-size: 15.5pt;
  line-height: 1.4;
  color: #f3d9d4;
  margin-bottom: 3mm;
}
.cover-doc {
  font-size: 10.4pt;
  color: #c9a8a2;
  margin-bottom: 18mm;
}
.cover-meta {
  width: 118mm;
  margin-bottom: 6mm;
}
.cover-row {
  display: flex;
  padding: 2mm 0;
  border-bottom: .4pt solid #3b1d20;
}
.cover-row span:first-child {
  width: 34mm;
  color: #b98a84;
  font-size: 7.2pt;
  letter-spacing: 1.3pt;
  font-weight: 700;
}
.cover-row span:last-child {
  color: #f0ddd8;
  font-size: 8.8pt;
}
.cover-foot {
  position: absolute;
  bottom: 22mm;
  font-size: 8pt;
  color: #8f6b66;
}

/* ------------------------------------------------------------- typography */
h1, h2, h3, h4 {
  font-family: "DejaVu Sans", "Liberation Sans", sans-serif;
  color: #7f1d1d;
  page-break-after: avoid;
}
h1 {
  font-size: 18pt;
  line-height: 1.14;
  margin: 0 0 6pt 0;
  padding-bottom: 4pt;
  border-bottom: 1.5pt solid #b91c1c;
  page-break-after: avoid;
  string-set: chapter content();
}
p.backlink {
  text-align: right;
  font-size: 7.4pt;
  margin: -2pt 0 8pt 0;
  page-break-after: avoid;
}
p.backlink a { color: #9a7b7b; }
p.figcaption {
  text-align: center;
  font-size: 7.6pt;
  color: #6b7280;
  font-style: italic;
  margin: -1pt 0 9pt 0;
  page-break-before: avoid;
}
h2 {
  font-size: 12pt;
  line-height: 1.22;
  margin: 13pt 0 5pt 0;
}
h3 {
  font-size: 10pt;
  margin: 10pt 0 3pt 0;
  color: #991b1b;
}
p {
  margin: 0 0 5.5pt 0;
  text-align: justify;
  hyphens: auto;
  orphans: 2;
  widows: 2;
}
strong { color: #111827; }
a { color: #991b1b; text-decoration: none; }
ul, ol { margin: 0 0 6pt 0; padding-left: 15pt; }
li { margin-bottom: 1.8pt; page-break-inside: avoid; }
li > p { margin-bottom: 1.5pt; }

/* -------------------------------------------------------------------- toc */
#table-of-contents {
  page-break-before: always;
  margin-top: 0;
}
#toc {
  page-break-after: always;
  margin-top: 3pt;
}
#toc ul {
  list-style: none;
  margin: 0;
  padding: 0;
  column-count: 2;
  column-gap: 9mm;
}
#toc li {
  margin: 0;
  padding: 0;
  line-height: 1.38;
  break-inside: avoid;
}
#toc li.toc1 {
  font-weight: 700;
  font-size: 8.7pt;
  margin-top: 4.5pt;
}
#toc li.toc1 > a { color: #7f1d1d; }
#toc li.toc2 {
  font-size: 7.9pt;
  margin-left: 8pt;
}
#toc li.toc2 > a { color: #374151; }
#toc a::after {
  content: leader('.') target-counter(attr(href), page);
  color: #9a7b7b;
  font-weight: 400;
}

/* ---------------------------------------------------------------- tables */
table {
  width: 100%;
  border-collapse: collapse;
  margin: 4pt 0 8pt 0;
  font-size: 7.7pt;
  line-height: 1.3;
  page-break-inside: avoid;
}
h1[id^="appendix-a"] { page-break-before: always; }
thead { display: table-header-group; }
th {
  background: #7f1d1d;
  color: #ffffff;
  text-align: left;
  font-weight: 700;
  padding: 3pt 4pt;
  border: .5pt solid #7f1d1d;
}
td {
  padding: 2.6pt 4pt;
  border: .5pt solid #e5cfcf;
  vertical-align: top;
}
tbody tr:nth-child(even) td { background: #fbf4f4; }
tr { page-break-inside: avoid; }

/* ----------------------------------------------------------------- code */
code {
  font-family: "DejaVu Sans Mono", monospace;
  font-size: 7.4pt;
  background: #f6eded;
  color: #7f1d1d;
  padding: .3pt 1.5pt;
  border-radius: 1.5pt;
}
pre {
  background: #fcf7f7;
  border: .5pt solid #ecdada;
  border-left: 2.8pt solid #b91c1c;
  border-radius: 2pt;
  padding: 5.5pt 7pt;
  margin: 4pt 0 7pt 0;
  page-break-inside: avoid;
  page-break-before: avoid;
}
pre code {
  background: transparent;
  color: #1f2937;
  padding: 0;
  font-size: 6.9pt;
  line-height: 1.3;
  white-space: pre-wrap;
  word-wrap: break-word;
}

/* --------------------------------------------------------------- misc */
blockquote {
  margin: 6pt 0;
  padding: 4pt 9pt;
  background: #fdf3f3;
  border-left: 2.6pt solid #dc2626;
  color: #4b2a2a;
}
blockquote p { margin: 0 0 2pt 0; }
hr {
  border: none;
  border-top: .5pt solid #e5cfcf;
  margin: 10pt 0;
}
img {
  max-width: 100%;
  max-height: 118mm;
  width: auto;
  display: block;
  margin: 6pt auto 4pt auto;
  border: .6pt solid #e5cfcf;
  border-radius: 3pt;
  page-break-inside: avoid;
}
"""


def build_toc(body_html: str) -> str:
    """Create a two-level TOC with dotted leaders and page numbers."""
    pattern = re.compile(r'<h([12]) id="([^"]+)"[^>]*>(.*?)</h\1>', re.S)
    skip = {"Document Information", "Table of Contents"}
    items: list[str] = []
    for match in pattern.finditer(body_html):
        level = int(match.group(1))
        anchor = match.group(2)
        label = html_lib.unescape(re.sub(r"<[^>]+>", "", match.group(3))).strip()
        if label in skip:
            continue
        css = "toc1" if level == 1 else "toc2"
        items.append(f'<li class="{css}"><a href="#{anchor}">{label}</a></li>')
    return '<nav id="toc"><ul>' + "".join(items) + "</ul></nav>"


def main() -> None:
    source_text = SOURCE.read_text(encoding="utf-8")
    if COVER_MARKER not in source_text:
        raise SystemExit(f"cover marker not found in {SOURCE}")
    body_md = source_text.split(COVER_MARKER, 1)[1].strip()

    body_html = markdown.markdown(
        body_md,
        extensions=["tables", "fenced_code", "toc", "sane_lists", "attr_list"],
        extension_configs={"toc": {"permalink": False}},
    )

    toc_html = build_toc(body_html)
    body_html, count = re.subn(
        r'(<h2 id="table-of-contents"[^>]*>.*?</h2>)',
        lambda m: m.group(1) + toc_html,
        body_html,
        count=1,
        flags=re.S,
    )
    if not count:
        body_html = toc_html + body_html

    document = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>HashCrypt — Technical Report</title>
<meta name="author" content="Team E DEPI">
<meta name="description" content="Technical report for HashCrypt 2.1.0: identification, cracking engine, audit logging, interfaces, installation, hands-on evaluation, performance and security posture.">
<meta name="keywords" content="hash identification, password recovery, Python, SQLite, Flask, concurrency">
<style>{CSS}</style>
</head>
<body>
{COVER_HTML}
{body_html}
</body>
</html>
"""

    renderer = HTML(string=document, base_url=str(BASE))
    pdf = renderer.render()
    pdf.write_pdf(str(OUTPUT))
    print(f"wrote {OUTPUT} ({len(pdf.pages)} pages, "
          f"{OUTPUT.stat().st_size / 1024:.0f} KiB)")


if __name__ == "__main__":
    main()
