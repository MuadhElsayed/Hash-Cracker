#!/usr/bin/env python3
"""
Build the HashCrypt technical-report PowerPoint deck.

Usage:
    python3 docs/build_pptx.py

Requirements:
    pip install python-pptx qrcode[pil]

Produces docs/HashCrypt_Project_Presentation.pptx: a 16:9 deck with native
diagrams, speaker notes, report figures and a repository QR code.
"""

from __future__ import annotations

from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

BASE = Path(__file__).resolve().parent
ASSETS = BASE / "assets"
OUTPUT = BASE / "HashCrypt_Project_Presentation.pptx"
QR_FILE = BASE / "repo_qr.png"
REPO = "https://github.com/MuadhElsayed/Hash-Cracker"
TOTAL = 24

# ---------------------------------------------------------------------------
# Palette and type
# ---------------------------------------------------------------------------

BG = RGBColor(0x0F, 0x07, 0x08)
CARD = RGBColor(0x1A, 0x0E, 0x10)
CARD2 = RGBColor(0x22, 0x12, 0x15)
BLACK = RGBColor(0x08, 0x04, 0x05)
RED = RGBColor(0xFF, 0x4D, 0x4D)
DARKRED = RGBColor(0xB9, 0x1C, 0x1C)
DEEP = RGBColor(0x7F, 0x1D, 0x1D)
ORANGE = RGBColor(0xFF, 0x7A, 0x45)
TEXT = RGBColor(0xF5, 0xE9, 0xE6)
MUTED = RGBColor(0xC9, 0xA8, 0xA2)
DIM = RGBColor(0x8F, 0x6B, 0x66)
LINE = RGBColor(0x3B, 0x1D, 0x20)
GREEN = RGBColor(0x4A, 0xDE, 0x80)
GOLD = RGBColor(0xF5, 0xB7, 0x5B)

FONT = "Arial"
MONO = "Consolas"


# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------

def new_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BG
    glow = slide.shapes.add_shape(
        MSO_SHAPE.OVAL, Inches(10.6), Inches(-1.8), Inches(4.8), Inches(4.8)
    )
    glow.fill.solid()
    glow.fill.fore_color.rgb = RGBColor(0x22, 0x0D, 0x10)
    glow.line.fill.background()
    glow.shadow.inherit = False
    return slide


def add_rect(slide, x, y, w, h, fill=CARD, line=None, radius=None,
             line_width=0.75):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(
        shape_type, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    if radius:
        shape.adjustments[0] = radius
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_width)
    shape.shadow.inherit = False
    return shape


def add_line(slide, x1, y1, x2, y2, color=LINE, width=1.0):
    line = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    line.line.color.rgb = color
    line.line.width = Pt(width)
    return line


def add_arrow(slide, x1, y1, x2, y2, color=RED, width=1.25):
    line = add_line(slide, x1, y1, x2, y2, color, width)
    ln = line.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn("a:tailEnd"))
    tail.set("type", "triangle")
    tail.set("w", "med")
    tail.set("len", "med")
    return line


def add_text(slide, text, x, y, w, h, size=12, color=TEXT, bold=False,
             font=FONT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
             italic=False, spacing=1.0, margin=0.0):
    box = slide.shapes.add_textbox(
        Inches(x), Inches(y), Inches(w), Inches(h)
    )
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin)
    tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = anchor
    for index, line in enumerate(text.split("\n")):
        paragraph = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        paragraph.alignment = align
        paragraph.line_spacing = spacing
        run = paragraph.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return box


def add_rich(slide, parts, x, y, w, h, size=12, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, spacing=1.0):
    box = slide.shapes.add_textbox(
        Inches(x), Inches(y), Inches(w), Inches(h)
    )
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    paragraph = tf.paragraphs[0]
    paragraph.alignment = align
    paragraph.line_spacing = spacing
    for part in parts:
        run = paragraph.add_run()
        run.text = part["text"]
        run.font.name = part.get("font", FONT)
        run.font.size = Pt(part.get("size", size))
        run.font.bold = part.get("bold", False)
        run.font.italic = part.get("italic", False)
        run.font.color.rgb = part.get("color", TEXT)
    return box


def add_bullets(slide, items, x, y, w, h, size=11, color=TEXT,
                bullet_color=RED, spacing=5, line_spacing=1.0,
                bullet="•"):
    box = slide.shapes.add_textbox(
        Inches(x), Inches(y), Inches(w), Inches(h)
    )
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for index, item in enumerate(items):
        paragraph = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        paragraph.space_after = Pt(spacing)
        paragraph.line_spacing = line_spacing
        marker = paragraph.add_run()
        marker.text = bullet + "  "
        marker.font.name = FONT
        marker.font.size = Pt(size)
        marker.font.bold = True
        marker.font.color.rgb = bullet_color
        if isinstance(item, tuple):
            title, body = item
            run = paragraph.add_run()
            run.text = title
            run.font.name = FONT
            run.font.size = Pt(size)
            run.font.bold = True
            run.font.color.rgb = color
            if body:
                run = paragraph.add_run()
                run.text = "  " + body
                run.font.name = FONT
                run.font.size = Pt(size)
                run.font.color.rgb = MUTED
        else:
            run = paragraph.add_run()
            run.text = item
            run.font.name = FONT
            run.font.size = Pt(size)
            run.font.color.rgb = color
    return box


def add_chip(slide, text, x, y, w=None, h=0.28, fill=CARD2,
             color=TEXT, line=LINE, size=8.5, bold=False):
    if w is None:
        w = max(0.7, 0.085 * len(text) + 0.28)
    shape = add_rect(slide, x, y, w, h, fill=fill, line=line, radius=0.25)
    add_text(slide, text, x + 0.12, y + 0.02, w - 0.24, h - 0.04,
             size=size, color=color, bold=bold, anchor=MSO_ANCHOR.MIDDLE)
    return shape


def add_kicker_title(slide, kicker, title, size=28):
    add_rect(slide, 0.65, 0.36, 0.08, 0.18, RED)
    add_text(slide, kicker.upper(), 0.84, 0.31, 10.8, 0.26,
             size=8.5, color=RED, bold=True)
    add_text(slide, title, 0.65, 0.65, 12.0, 0.7,
             size=size, color=TEXT, bold=True, spacing=0.95)
    add_rect(slide, 0.65, 1.39, 0.9, 0.035, RED)


def add_footer(slide, number):
    add_line(slide, 0.65, 7.1, 12.68, 7.1, LINE, 0.5)
    add_text(slide, "HashCrypt 2.1.0  ·  Technical Report", 0.65, 7.16,
             7.0, 0.2, size=7.8, color=DIM)
    add_text(slide, f"{number:02d} / {TOTAL:02d}", 10.7, 7.16,
             1.98, 0.2, size=7.8, color=DIM, align=PP_ALIGN.RIGHT)


def add_note(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def add_table(slide, rows, x, y, widths, row_h=0.44, header_h=0.4,
              size=9.2, header_size=8.5, header_fill=DEEP,
              body_fill=CARD, alt_fill=CARD2, first_col_mono=False):
    total_w = sum(widths)
    add_rect(slide, x, y, total_w, header_h, header_fill)
    cursor = x
    for index, cell in enumerate(rows[0]):
        add_text(slide, str(cell), cursor + 0.1, y + 0.03,
                 widths[index] - 0.2, header_h - 0.06, size=header_size,
                 color=TEXT, bold=True, anchor=MSO_ANCHOR.MIDDLE)
        cursor += widths[index]
    for row_index, row in enumerate(rows[1:]):
        row_y = y + header_h + row_index * row_h
        fill = body_fill if row_index % 2 == 0 else alt_fill
        add_rect(slide, x, row_y, total_w, row_h, fill)
        add_line(slide, x, row_y + row_h, x + total_w, row_y + row_h, LINE, 0.4)
        cursor = x
        for col_index, cell in enumerate(row):
            add_text(slide, str(cell), cursor + 0.1, row_y + 0.02,
                     widths[col_index] - 0.2, row_h - 0.04, size=size,
                     color=TEXT if col_index == 0 else MUTED,
                     font=MONO if (first_col_mono and col_index == 0) else FONT,
                     anchor=MSO_ANCHOR.MIDDLE)
            cursor += widths[col_index]


# ---------------------------------------------------------------------------
# Slides
# ---------------------------------------------------------------------------

def slide_cover(prs):
    slide = new_slide(prs)
    add_text(
        slide,
        "·····▒▒ 8748a4cc a4669712 7220c1f1 329fa639 232c9a7a e8e0e3e7 8d9ec330 ▒▒·····",
        0.8, 0.55, 11.7, 0.3, size=7.5, color=DEEP, font=MONO,
    )
    add_text(slide, "2.1", 9.35, 0.85, 3.2, 2.3, size=150,
             color=RGBColor(0x2A, 0x11, 0x14), bold=True,
             align=PP_ALIGN.RIGHT, spacing=0.8)
    add_text(slide, "TECHNICAL REPORT  ·  2026", 0.8, 1.55, 6.0, 0.3,
             size=9, color=RED, bold=True)
    add_rich(slide, [
        {"text": "HASH", "color": TEXT},
        {"text": "CRYPT", "color": RED},
    ], 0.8, 1.88, 10.0, 1.2, size=56, spacing=0.9)
    add_rect(slide, 0.84, 3.2, 2.4, 0.055, RED)
    add_text(slide, "Hash identification and password-auditing toolkit",
             0.8, 3.48, 10.0, 0.45, size=20, color=TEXT)
    add_text(
        slide,
        "Design, implementation and security posture of a compact Python toolkit.",
        0.8, 4.0, 9.5, 0.35, size=12, color=MUTED,
    )
    chips = ["v2.1.0", "4 phases", "Python 3.9 – 3.13", "MIT licence"]
    cursor = 0.8
    for chip in chips:
        width = max(0.9, 0.085 * len(chip) + 0.35)
        add_chip(slide, chip, cursor, 4.75, w=width, h=0.3,
                 fill=CARD, line=LINE, color=TEXT, size=8.5)
        cursor += width + 0.12
    add_text(slide, "PREPARED BY", 0.8, 5.2, 1.3, 0.2,
             size=7.5, color=RED, bold=True)
    add_text(slide, "Team E DEPI", 2.1, 5.16, 5.0, 0.28,
             size=11.5, color=TEXT, bold=True)
    add_text(slide, "TRACK", 0.8, 5.53, 1.3, 0.2,
             size=7.5, color=RED, bold=True)
    add_text(slide, "Vulnerability Analyst and Penetration Testing",
             2.1, 5.49, 8.0, 0.25, size=9.8, color=MUTED)
    add_text(slide, "SUPERVISOR", 0.8, 5.86, 1.3, 0.2,
             size=7.5, color=RED, bold=True)
    add_text(slide, "Mostafa Abdel Moneim Ali Shokran",
             2.1, 5.82, 8.0, 0.25, size=9.8, color=MUTED)
    add_line(slide, 0.8, 6.55, 12.5, 6.55, LINE, 0.75)
    add_text(slide, "github.com/MuadhElsayed/Hash-Cracker", 0.8, 6.7,
             7.0, 0.25, size=9, color=MUTED, font=MONO)
    add_text(slide, "Repository main  ·  7 December 2026",
             7.2, 6.7, 5.3, 0.25, size=9, color=DIM, align=PP_ALIGN.RIGHT)
    add_note(
        slide,
        "Welcome. This is the technical report on HashCrypt 2.1.0, a compact "
        "Python toolkit for hash identification and password auditing. The deck "
        "follows the written report section by section: background and system "
        "overview, the identification and cracking engines, audit logging and "
        "interfaces, installation, hands-on evaluation, the dashboard finding "
        "and fix, performance, security and limitations. The report is aligned to "
        "the current main branch and its 45-check suite. It was prepared by "
        "Team E DEPI on the Vulnerability Analyst and Penetration Testing track, "
        "under the supervision of Mostafa Abdel Moneim Ali Shokran."
    )
    return slide


def slide_contents(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "Contents", "Fifteen sections, one review.")
    items = [
        ("01", "Document & abstract", "Sections 1–2: purpose, scope and method."),
        ("02", "Background & system", "Sections 3–4: hash properties, four phases."),
        ("03", "Identification", "Section 5: markers, signatures, ranked candidates."),
        ("04", "Cracking engine", "Section 6: dictionary, brute force, concurrency."),
        ("05", "Audit & interfaces", "Sections 7–8: SQLite schema, CLI, dashboard."),
        ("06", "Evaluation & close", "Sections 9–15: install, tests, finding & fix, security."),
    ]
    for index, (number, title, body) in enumerate(items):
        col, row = index % 2, index // 2
        x = 0.65 + col * 6.15
        y = 1.68 + row * 1.55
        add_rect(slide, x, y, 5.9, 1.28, CARD, LINE, radius=0.06)
        add_text(slide, number, x + 0.2, y + 0.2, 0.55, 0.45,
                 size=18, color=RED, bold=True)
        add_text(slide, title, x + 0.8, y + 0.18, 4.8, 0.32,
                 size=13.5, color=TEXT, bold=True)
        add_text(slide, body, x + 0.8, y + 0.58, 4.8, 0.5,
                 size=9.8, color=MUTED, spacing=1.05)
    add_text(slide, "From an opaque digest to a reviewable result.",
             0.65, 6.55, 11.5, 0.3, size=11, color=DIM, italic=True)
    add_footer(slide, 2)
    add_note(
        slide,
        "The report has fifteen sections and two appendices. The talk follows "
        "the same order in six movements: document and abstract; background and "
        "system; identification; the cracking engine; audit and interfaces; and "
        "the evaluation, finding and close. The written report is the exhaustive "
        "version; this deck keeps the argument and the evidence."
    )


def slide_document_info(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "00 · Document control", "Document information.")
    rows = [
        ["Field", "Value"],
        ["Title", "HashCrypt — Technical Report"],
        ["Prepared by", "Team E DEPI"],
        ["Track", "Vulnerability Analyst and Penetration Testing"],
        ["Supervisor", "Mostafa Abdel Moneim Ali Shokran"],
        ["Organization", "Digital Egypt Pioneers Initiative (DEPI)"],
        ["Subject project", "HashCrypt v2.1.0, MIT License"],
        ["Audience", "Engineering reviewers, hiring panels and instructors"],
        ["Method", "Static source review plus hands-on CLI and dashboard evaluation"],
    ]
    add_table(slide, rows, 0.65, 1.65, [2.3, 9.7],
              row_h=0.40, header_h=0.36, size=8.8, header_size=8.2)
    add_rect(slide, 0.65, 5.42, 12.0, 1.2, CARD, LINE, radius=0.04)
    add_rect(slide, 0.65, 5.42, 0.08, 1.2, RED)
    add_text(slide, "SCOPE AND USE NOTICE", 0.95, 5.54, 4.0, 0.22,
             size=8.2, color=RED, bold=True)
    add_text(
        slide,
        "Credential auditing intended for coursework, controlled lab exercises and "
        "assessments the operator owns or has written approval to perform. Every hash "
        "cracked in the report was generated for demonstration; no third-party account, "
        "system or data was accessed.",
        0.95, 5.78, 11.4, 0.7, size=8.8, color=MUTED, spacing=1.05,
    )
    add_footer(slide, 3)
    add_note(
        slide,
        "This page fixes the document's scope. The report was prepared by Team E "
        "DEPI on the Vulnerability Analyst and Penetration Testing track, supervised "
        "by Mostafa Abdel Moneim Ali Shokran. The subject is HashCrypt 2.1.0 on "
        "the current main branch under the MIT licence. The method is a static review of the "
        "full source tree plus hands-on execution of the CLI and the local dashboard "
        "in an isolated environment. The use notice is deliberately explicit: the "
        "work is limited to systems and hashes the operator owns or has written "
        "approval to test."
    )


def slide_abstract(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "01 · Abstract", "A compact toolkit, evaluated end to end.")
    add_text(
        slide,
        "HashCrypt identifies the likely algorithm behind an unknown password hash "
        "and recovers the plaintext through dictionary and brute-force search. One "
        "engine serves a console and a local Flask dashboard, and every completed "
        "session is written to a SQLite audit log.",
        0.65, 1.7, 6.6, 1.55, size=12, color=TEXT, spacing=1.12,
    )
    add_text(
        slide,
        "The report documents the four internal phases, walks through the source, "
        "and evaluates the tool directly: the CLI and dashboard were exercised "
        "end-to-end, the self-test suite was expanded to 45 checks, and a concrete "
        "dashboard state-management defect was reproduced, fixed and regression-tested.",
        0.65, 3.35, 6.6, 1.5, size=10.2, color=MUTED, spacing=1.12,
    )
    tiles = [
        ("14", "algorithm names", "12 hashlib + MD4 + NTLM"),
        ("4", "internal phases", "identify · search · interface · audit"),
        ("45", "core checks", "13 dashboard API · 3 browser tests"),
    ]
    for index, (number, label, detail) in enumerate(tiles):
        y = 1.7 + index * 1.2
        add_rect(slide, 7.55, y, 5.1, 1.02, CARD, LINE, radius=0.05)
        add_text(slide, number, 7.75, y + 0.16, 1.0, 0.55,
                 size=28, color=RED, bold=True)
        add_text(slide, label, 8.85, y + 0.18, 3.5, 0.26,
                 size=10.5, color=TEXT, bold=True)
        add_text(slide, detail, 8.85, y + 0.52, 3.5, 0.3,
                 size=8.5, color=MUTED)
    add_rect(slide, 0.65, 5.2, 12.0, 0.55, CARD2, LINE, radius=0.04)
    for index, (value, label) in enumerate([
        ("35", "rules"), ("6", "CLI commands"), ("5", "web endpoints"),
        ("16", "audit columns"), ("5", "Python versions"),
    ]):
        x = 0.9 + index * 2.35
        add_text(slide, value, x, 5.3, 0.55, 0.3, size=13, color=RED, bold=True)
        add_text(slide, label, x + 0.48, 5.34, 1.75, 0.25, size=8.5, color=MUTED)
    add_rect(slide, 0.65, 5.95, 12.0, 0.58, CARD, LINE, radius=0.04)
    add_rect(slide, 0.65, 5.95, 0.08, 0.58, RED)
    add_text(slide, "One engine · two interfaces · one audit log · fixed and regression-tested.",
             0.9, 6.08, 11.5, 0.3, size=12, color=TEXT, bold=True)
    add_footer(slide, 4)
    add_note(
        slide,
        "This is the one-slide summary. HashCrypt supports fourteen algorithm names: "
        "twelve hashlib-backed digests, MD4 with a pure-Python fallback, and NTLM. "
        "It is organised as four phases: "
        "identification, candidate search, interfaces and audit logging. The review "
        "confirmed the engine behaves as documented and found one concrete defect in "
        "the dashboard's result panel; that defect was reproduced, fixed and covered by "
        "regression tests. The supporting numbers are thirty-five identification rules, "
        "six CLI commands, five web endpoints, sixteen audit columns, five Python "
        "versions in CI, 45 core checks and three browser tests."
    )


def slide_introduction(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "01 · Introduction", "Why opaque digests need a repeatable workflow.")
    samples = [
        ("MD5  ·  32 HEX", "e10adc3949ba59abbe56e057f20f883e"),
        ("SHA-256  ·  64 HEX", "8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92"),
        ("BCRYPT  ·  STRUCTURED", "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/HS.iK8i"),
    ]
    for index, (label, value) in enumerate(samples):
        y = 1.68 + index * 1.34
        add_rect(slide, 0.65, y, 5.35, 1.1, CARD, LINE, radius=0.05)
        add_text(slide, label, 0.85, y + 0.13, 4.9, 0.25,
                 size=8.2, color=RED, bold=True)
        add_text(slide, value, 0.85, y + 0.45, 4.95, 0.45,
                 size=8.0 if len(value) > 50 else 9.0, color=TEXT, font=MONO)
    cards = [
        ("Purpose", "Identify the algorithm, then recover the plaintext — and keep a record."),
        ("Scope", "v2.1.0 identification, dictionary and brute force, audit, CLI and dashboard."),
        ("Out of scope", "GPU cracking, rule-based mangling, salted-format recovery."),
        ("Method", "Source review plus hands-on CLI and dashboard evaluation."),
    ]
    for index, (title, body) in enumerate(cards):
        col, row = index % 2, index // 2
        x = 6.3 + col * 3.2
        y = 1.68 + row * 1.65
        add_rect(slide, x, y, 3.0, 1.4, CARD2, LINE, radius=0.06)
        add_text(slide, title, x + 0.18, y + 0.18, 2.65, 0.3,
                 size=11.5, color=TEXT, bold=True)
        add_text(slide, body, x + 0.18, y + 0.58, 2.65, 0.7,
                 size=8.8, color=MUTED, spacing=1.05)
    add_rect(slide, 0.65, 5.9, 12.0, 0.62, CARD, LINE, radius=0.04)
    add_rect(slide, 0.65, 5.9, 0.08, 0.62, RED)
    add_text(slide, "The report follows the v2.1.0 source and a live functional evaluation.",
             0.9, 6.04, 11.5, 0.3, size=11.5, color=TEXT, bold=True)
    add_footer(slide, 5)
    add_note(
        slide,
        "Start with the practical problem. A digest does not announce its algorithm: "
        "32 hex characters could be MD5, NTLM or MD4; 64 could be SHA-256, SHA3-256 "
        "or BLAKE2s; a bcrypt string identifies itself. The report covers version "
        "2.1.0 only, and it deliberately excludes GPU cracking, rule-based mangling "
        "and salted-format recovery. The method is source review plus a live run of "
        "both interfaces in a disposable environment."
    )


def slide_background(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "02 · Background", "Fast hashes are cheap to guess.")
    add_rect(slide, 0.65, 1.65, 5.85, 4.0, CARD, LINE, radius=0.05)
    add_text(slide, "THREE PROPERTIES", 0.9, 1.85, 3.0, 0.25,
             size=9, color=RED, bold=True)
    add_text(slide, "What a cryptographic hash promises", 0.9, 2.15, 5.0, 0.35,
             size=15, color=TEXT, bold=True)
    add_bullets(slide, [
        ("Preimage resistance.", "The input cannot practically be recovered from the digest alone."),
        ("Second-preimage resistance.", "A different input should not produce the same digest."),
        ("Collision resistance.", "Two distinct inputs should not share one digest."),
    ], 0.9, 2.75, 5.2, 2.5, size=10.2, bullet_color=RED, spacing=10)
    add_rect(slide, 6.8, 1.65, 5.85, 4.0, CARD2, LINE, radius=0.05)
    add_text(slide, "WHY IT MATTERS", 7.05, 1.85, 3.0, 0.25,
             size=9, color=ORANGE, bold=True)
    add_text(slide, "Ambiguity is the normal case", 7.05, 2.15, 5.0, 0.35,
             size=15, color=TEXT, bold=True)
    add_bullets(slide, [
        "MD5 and NTLM are both 32 lowercase hex characters.",
        "SHA-256, SHA3-256 and BLAKE2s-256 are all 64.",
        "An auditor needs a record of what was tried, against what, and with what result.",
        "Password-hashing schemes add a work factor and a salt; these fast hashes do not.",
    ], 7.05, 2.75, 5.2, 2.7, size=9.8, bullet_color=ORANGE, spacing=8)
    add_text(slide, "HashCrypt identifies and searches fast, unsalted hashes; bcrypt and Argon2 are identified only.",
             0.65, 6.0, 11.8, 0.45, size=11, color=MUTED, italic=True)
    add_footer(slide, 6)
    add_note(
        slide,
        "A hash is one-way and deterministic, but those properties do not make it a "
        "password store. MD5, SHA-256, BLAKE2 and NTLM are deliberately fast, so they "
        "are cheap to search. The practical ambiguity is real: MD5 and NTLM collide "
        "at 32 hex characters, and three common algorithms share 64. Identification "
        "narrows the field, but an auditor also needs a record of what was attempted. "
        "Those two problems are exactly what the identifier and the audit log answer."
    )


def slide_system(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "02 · System overview", "Four phases, one pipeline.")
    phases = [
        ("IDENTIFICATION", "identifier.py", "Length, charset and structural markers; ranks candidates."),
        ("SEARCH", "cracker.py", "Dictionary and brute force; threads or processes; cooperative abort."),
        ("INTERFACES", "cli.py  ·  webapp.py", "Console with six commands and a local Flask dashboard."),
        ("AUDIT", "storage.py", "SQLite crack_sessions and wordlist_stats; history and stats queries."),
    ]
    for index, (label, module, body) in enumerate(phases):
        y = 1.65 + index * 1.12
        fill = RGBColor(0x2D, 0x13, 0x17) if index in (0, 2) else CARD
        add_rect(slide, 0.65, y, 12.0, 0.9, fill, LINE, radius=0.04)
        add_text(slide, label, 0.9, y + 0.2, 1.75, 0.25,
                 size=8.2, color=RED, bold=True)
        add_text(slide, module, 0.9, y + 0.48, 2.7, 0.25,
                 size=8.5, color=ORANGE, font=MONO)
        add_text(slide, body, 3.8, y + 0.24, 8.5, 0.45,
                 size=11.5, color=TEXT, bold=True)
        if index < 3:
            add_arrow(slide, 1.28, y + 0.93, 1.28, y + 1.08, RED, 1.0)
    add_text(slide, "One engine, two interfaces, one audit log — the CLI and dashboard share the same functions.",
             0.65, 6.2, 10.2, 0.35, size=10.5, color=MUTED)
    add_chip(slide, "stdlib core", 10.9, 6.2, w=1.55, h=0.3,
             fill=CARD, line=RED, color=RED, size=8.5, bold=True)
    add_footer(slide, 7)
    add_note(
        slide,
        "The codebase is four cooperating phases. Identification reads length, charset "
        "and structural markers. Search runs the dictionary or brute-force engine, with "
        "threads by default and processes behind the -p flag. Interfaces are the CLI and "
        "the optional Flask dashboard. Audit writes every completed session to SQLite. "
        "The phases are deliberately thin: the identifier does not know the cracker, and "
        "both interfaces call the same engine, so they cannot drift apart."
    )


def slide_project_layout(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "02 · Project layout", "Seven components, one responsibility each.")
    rows = [
        ["Component", "Responsibility"],
        ["Identification module", "Length, charset and marker analysis; ranks candidate algorithms."],
        ["Cracking engine", "Dictionary and brute force; threading and multiprocessing."],
        ["Audit store", "SQLite schema, write path, history and stats queries."],
        ["Command-line interface", "Six subcommands, live progress and a framed result."],
        ["Web dashboard", "Five JSON endpoints and one page; loopback only."],
        ["Bundled wordlist", "33-entry demonstration list used when no path is supplied."],
        ["Self-test suite", "Identification, both engines, NTLM/MD4 and the audit store."],
    ]
    add_table(slide, rows, 0.65, 1.65, [3.1, 8.9],
              row_h=0.48, header_h=0.4, size=9.0, header_size=8.5)
    add_text(slide, "The identifier has no knowledge of the cracker; both interfaces call the same engine.",
             0.65, 5.75, 11.8, 0.3, size=9.5, color=MUTED, italic=True)
    add_footer(slide, 8)
    add_note(
        slide,
        "The project is a small, flat Python package. The identification module, the "
        "cracking engine and the audit store are the functional core. The CLI and the "
        "Flask dashboard are thin front ends over the same functions. The bundled "
        "wordlist is a 33-entry demonstration list, and the self-test suite covers "
        "identification, both engines, the NTLM/MD4 fallback and storage. There are no "
        "circular dependencies."
    )


def slide_identification(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "03 · Identification", "Narrow the field, then rank the candidates.")
    steps = [
        "Input string",
        "15 structural markers",
        "Charset + length",
        "20 digest signatures",
        "Score → ranked list",
    ]
    for index, step in enumerate(steps):
        y = 1.65 + index * 0.78
        fill = RGBColor(0x2D, 0x13, 0x17) if index in (1, 4) else CARD
        add_rect(slide, 0.65, y, 5.0, 0.56, fill, LINE, radius=0.06)
        add_text(slide, step, 0.9, y + 0.14, 4.4, 0.28,
                 size=10.5, color=TEXT, bold=(index in (1, 4)))
        if index < 4:
            add_arrow(slide, 3.05, y + 0.58, 3.05, y + 0.73, RED, 1.0)
    add_rect(slide, 6.0, 1.65, 6.6, 3.7, CARD, LINE, radius=0.05)
    add_text(slide, "EXAMPLE  ·  32 HEX CHARACTERS", 6.25, 1.83, 5.8, 0.25,
             size=8.5, color=RED, bold=True)
    add_text(slide, "8621ffdbc5698829397d97767ac13db3", 6.25, 2.12, 5.9, 0.3,
             size=10.5, color=TEXT, font=MONO)
    candidates = [("MD5", 50), ("NTLM", 45), ("MD4", 30), ("MD2", 20), ("RIPEMD128", 20)]
    for index, (name, pct) in enumerate(candidates):
        y = 2.62 + index * 0.46
        add_text(slide, name, 6.25, y, 1.05, 0.25,
                 size=9.0, color=TEXT, bold=True)
        add_rect(slide, 7.4, y + 0.04, 3.4, 0.16, CARD2, None, radius=0.2)
        add_rect(slide, 7.4, y + 0.04, 3.4 * pct / 100, 0.16,
                 RED if index == 0 else ORANGE if index == 1 else DIM,
                 None, radius=0.2)
        add_text(slide, f"{pct}%", 10.9, y - 0.01, 0.5, 0.25,
                 size=8.8, color=MUTED, align=PP_ALIGN.RIGHT)
    add_text(slide, "Length narrows the field; 32 hex remains inherently ambiguous.",
             6.25, 4.95, 6.0, 0.3, size=8.8, color=MUTED, italic=True)
    add_rect(slide, 0.65, 5.55, 12.0, 0.6, CARD2, LINE, radius=0.04)
    add_text(slide, "score = base confidence  ×  hex penalty  ×  case penalty",
             0.9, 5.68, 7.5, 0.3, size=10.5, color=TEXT, font=MONO)
    add_chip(slide, "35 rules", 11.0, 5.68, w=1.2, h=0.3,
             fill=CARD, line=RED, color=RED, size=8.5, bold=True)
    add_text(slide, "Markers win: $2b$ → bcrypt  ·  $6$ → SHA-512 crypt  ·  $argon2id$ → Argon2",
             0.65, 6.35, 11.8, 0.3, size=9.2, color=MUTED)
    add_footer(slide, 9)
    add_note(
        slide,
        "Identification runs two passes. First, fifteen structural markers look for "
        "self-describing formats such as bcrypt, Unix crypt, Argon2, PBKDF2 and SCRAM. "
        "A marker match is near-certain, at confidence 0.95 to 0.99, and is reported as "
        "identification-only if the engine cannot search it. Second, for plain hex "
        "strings, the analyser combines length and charset with twenty digest signatures "
        "and applies penalties for uppercase or non-hex input. The result is a ranked "
        "list, not a single verdict, which is the honest representation of a 32-character "
        "hex string that could be MD5, NTLM, MD4 or MD2."
    )


def slide_coverage(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "03 · Identification coverage", "Recognising a format is not the same as searching it.")
    add_rect(slide, 0.65, 1.65, 5.85, 4.05, CARD, LINE, radius=0.05)
    add_text(slide, "IDENTIFIED + CRACKABLE", 0.9, 1.85, 4.0, 0.25,
             size=9, color=GREEN, bold=True)
    add_text(slide, "Searchable by the built-in engine", 0.9, 2.15, 5.0, 0.35,
             size=14.5, color=TEXT, bold=True)
    crackable = [
        "MD5", "MD4", "NTLM", "SHA-1", "SHA-224", "SHA-256", "SHA-384", "SHA-512",
        "SHA3-224", "SHA3-256", "SHA3-384", "SHA3-512", "BLAKE2b-512", "BLAKE2s-256",
    ]
    for index, name in enumerate(crackable):
        col, row = index % 3, index // 3
        x = 0.9 + col * 1.72
        y = 2.65 + row * 0.4
        add_chip(slide, name, x, y, w=1.6, h=0.3,
                 fill=RGBColor(0x12, 0x2A, 0x1B), line=GREEN, color=GREEN,
                 size=8.0, bold=True)
    add_text(slide, "12 hashlib-backed digests + MD4 + NTLM", 0.9, 4.85, 5.0, 0.25,
             size=8.8, color=MUTED)
    add_rect(slide, 6.8, 1.65, 5.85, 4.05, CARD2, LINE, radius=0.05)
    add_text(slide, "IDENTIFIED ONLY", 7.05, 1.85, 4.0, 0.25,
             size=9, color=DIM, bold=True)
    add_text(slide, "Reported, but not searchable here", 7.05, 2.15, 5.0, 0.35,
             size=14.5, color=TEXT, bold=True)
    identified = [
        "bcrypt", "md5crypt ($1$)", "sha256crypt ($5$)", "sha512crypt ($6$)",
        "APR1", "Argon2 (i/id/d)", "PBKDF2", "SCRAM", "LM", "MySQL (old/new)",
        "Blowfish/Eggdrop", "CRC32", "MD2", "RIPEMD-128/160",
    ]
    for index, name in enumerate(identified):
        col, row = index // 7, index % 7
        x = 7.05 + col * 2.7
        y = 2.65 + row * 0.44
        add_text(slide, "·  " + name, x, y, 2.55, 0.28,
                 size=8.2, color=MUTED)
    add_text(slide, "14 algorithm names are searchable; the rest are identified so the operator knows what is in front of them.",
             0.65, 5.95, 11.8, 0.45, size=11, color=MUTED, italic=True)
    add_footer(slide, 10)
    add_note(
        slide,
        "This distinction is the single most important caveat in the tool. The engine "
        "can search MD5, NTLM, SHA-1, the SHA-2 and SHA-3 families, BLAKE2b-512 and "
        "BLAKE2s-256. It can identify bcrypt, md5crypt, sha256crypt, sha512crypt, APR1, "
        "Argon2, PBKDF2, SCRAM, LM, MySQL, Blowfish, CRC32, MD2 and RIPEMD, but it "
        "cannot search them. Recognising a format is not the same as being able to "
        "recover it, and the report keeps those two claims separate."
    )


def slide_engine(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "04 · Cracking engine", "Two ways to search, one result contract.")
    add_rect(slide, 0.65, 1.65, 5.9, 4.05, CARD, LINE, radius=0.05)
    add_text(slide, "DICTIONARY", 0.9, 1.85, 2.5, 0.25,
             size=9, color=RED, bold=True)
    add_text(slide, "A curated list, chunked across workers.", 0.9, 2.15, 5.1, 0.35,
             size=14, color=TEXT, bold=True)
    add_bullets(slide, [
        "Load, strip blanks, de-duplicate",
        "Split into workers × 4 chunks",
        "Apply salt, hash and compare",
        "One shared _probe_block",
    ], 0.9, 2.7, 5.2, 1.6, size=10.2, bullet_color=RED, spacing=5)
    add_rect(slide, 0.9, 4.45, 5.35, 0.55, CARD2, LINE, radius=0.04)
    add_text(slide, "chunk ≈ N / (workers × 4)", 1.05, 4.58, 3.8, 0.28,
             size=11, color=TEXT, font=MONO)
    add_text(slide, "threads by default  ·  -p for processes",
             0.9, 5.12, 5.3, 0.28, size=8.8, color=MUTED)
    add_rect(slide, 6.8, 1.65, 5.85, 4.05, CARD2, LINE, radius=0.05)
    add_text(slide, "BRUTE FORCE", 7.05, 1.85, 2.5, 0.25,
             size=9, color=ORANGE, bold=True)
    add_text(slide, "Every candidate, exactly once.", 7.05, 2.15, 5.0, 0.35,
             size=14, color=TEXT, bold=True)
    add_bullets(slide, [
        "Charset and length define the keyspace",
        "Each length split into disjoint slices",
        "Linear index → base-b candidate",
        "Memory independent of keyspace size",
    ], 7.05, 2.7, 5.1, 1.6, size=10.2, bullet_color=ORANGE, spacing=5)
    add_rect(slide, 7.05, 4.45, 5.3, 0.55, CARD, LINE, radius=0.04)
    add_text(slide, "_word_at_index(index, charset, length)", 7.2, 4.58, 5.0, 0.28,
             size=9.5, color=TEXT, font=MONO)
    add_text(slide, "disjoint half-open slices  ·  no shared queue",
             7.05, 5.12, 5.3, 0.28, size=8.8, color=MUTED)
    add_rect(slide, 0.65, 5.95, 12.0, 0.58, CARD, LINE, radius=0.04)
    add_rect(slide, 0.65, 5.95, 0.08, 0.58, RED)
    add_text(slide, "Both engines share _probe_block; a match is reported once, through one result contract.",
             0.9, 6.08, 11.5, 0.3, size=10.5, color=TEXT)
    add_footer(slide, 11)
    add_note(
        slide,
        "Both engines return the same result contract: found, plaintext, attempts, "
        "elapsed, rate, workers, engine and total candidates. Dictionary mode is the "
        "practical path: a curated wordlist is stripped, de-duplicated, split into "
        "roughly workers-times-four contiguous chunks, and scanned. Brute force treats "
        "the keyspace as a numeric range: _word_at_index maps a linear index directly "
        "to a base-b string, and each worker gets a disjoint half-open slice. Memory "
        "does not grow with the keyspace, and no shared queue or lock-protected "
        "iterator is needed. Both paths delegate the hash-and-compare step to the same "
        "_probe_block routine."
    )


def slide_concurrency(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "04 · Concurrency", "Parallelism is engineered, not assumed.")
    add_rect(slide, 0.65, 1.65, 5.45, 1.15, CARD, LINE, radius=0.05)
    add_text(slide, "THREADS", 0.88, 1.8, 2.0, 0.25, size=8.8, color=RED, bold=True)
    add_text(slide, "Shared memory, low start-up.", 0.88, 2.08, 4.8, 0.28,
             size=12.5, color=TEXT, bold=True)
    add_text(slide, "The GIL limits CPU-bound Python hashing.", 0.88, 2.4, 4.8, 0.25,
             size=9.2, color=MUTED)
    add_rect(slide, 0.65, 3.0, 5.45, 1.15, CARD2, LINE, radius=0.05)
    add_text(slide, "PROCESSES", 0.88, 3.15, 2.0, 0.25, size=8.8, color=ORANGE, bold=True)
    add_text(slide, "Separate interpreters, true multi-core.", 0.88, 3.43, 4.8, 0.28,
             size=12.5, color=TEXT, bold=True)
    add_text(slide, "IPC and start-up costs matter on short jobs.", 0.88, 3.75, 4.8, 0.25,
             size=9.2, color=MUTED)
    add_text(slide, "PROGRESS", 0.65, 4.55, 2.0, 0.25, size=8.8, color=RED, bold=True)
    add_text(slide, "Stop event checked every 4,096 hashes  ·  process sample every 250 ms.",
             0.65, 4.85, 5.3, 0.55, size=9.2, color=MUTED, spacing=1.05)
    add_rect(slide, 6.5, 1.65, 2.35, 0.55, CARD2, LINE, radius=0.05)
    add_text(slide, "Ctrl+C", 6.65, 1.78, 2.0, 0.25, size=10.5, color=TEXT, bold=True)
    add_rect(slide, 9.15, 1.65, 2.35, 0.55, CARD2, LINE, radius=0.05)
    add_text(slide, "Web Stop", 9.3, 1.78, 2.0, 0.25, size=10.5, color=TEXT, bold=True)
    add_arrow(slide, 7.67, 2.22, 7.67, 2.45, RED, 1.1)
    add_arrow(slide, 10.32, 2.22, 10.32, 2.45, RED, 1.1)
    add_rect(slide, 6.9, 2.5, 4.2, 0.58, CARD, RED, radius=0.05, line_width=1.2)
    add_text(slide, "threading.Event", 7.1, 2.63, 3.8, 0.28,
             size=11, color=TEXT, font=MONO, bold=True)
    add_arrow(slide, 8.35, 3.1, 8.35, 3.32, RED, 1.0)
    add_arrow(slide, 9.65, 3.1, 9.65, 3.32, RED, 1.0)
    add_rect(slide, 6.4, 3.38, 3.1, 0.8, CARD2, LINE, radius=0.05)
    add_text(slide, "thread / sequential", 6.55, 3.48, 2.8, 0.25,
             size=9.5, color=TEXT, bold=True)
    add_text(slide, "check every 4,096", 6.55, 3.76, 2.8, 0.25,
             size=8.5, color=MUTED)
    add_rect(slide, 8.65, 3.38, 3.1, 0.8, CARD2, LINE, radius=0.05)
    add_text(slide, "process workers", 8.8, 3.48, 2.8, 0.25,
             size=9.5, color=TEXT, bold=True)
    add_text(slide, "shared mp.Event", 8.8, 3.76, 2.8, 0.25,
             size=8.5, color=MUTED)
    add_arrow(slide, 7.95, 4.2, 7.95, 4.45, RED, 1.0)
    add_arrow(slide, 9.35, 4.2, 9.35, 4.45, RED, 1.0)
    add_rect(slide, 7.35, 4.5, 3.2, 0.5, CARD, LINE, radius=0.05)
    add_text(slide, "SearchAborted", 7.55, 4.61, 2.8, 0.25,
             size=10, color=RED, font=MONO, bold=True)
    add_arrow(slide, 8.95, 5.02, 8.95, 5.22, RED, 1.0)
    add_text(slide, "no audit row", 7.55, 5.3, 3.2, 0.25,
             size=9.5, color=MUTED, align=PP_ALIGN.CENTER)
    add_text(slide, "NTLM uses MD4 over UTF-16LE; a pure-Python RFC 1320 fallback keeps it working on OpenSSL 3.",
             0.65, 6.35, 11.8, 0.3, size=9.2, color=DIM, italic=True)
    add_footer(slide, 12)
    add_note(
        slide,
        "The concurrency design is honest about the GIL. Threads share memory and start "
        "quickly, but they do not saturate CPUs for small Python hash loops. Processes "
        "provide true multi-core throughput at the cost of start-up and IPC. Both paths "
        "support cooperative cancellation: Ctrl+C or the dashboard's Stop button sets a "
        "threading.Event, which is mirrored into a multiprocessing.Event for process "
        "workers. Workers check every 4,096 hashes and raise SearchAborted; the run is "
        "reported as aborted and deliberately not written to the audit log. NTLM has a "
        "separate portability concern: MD4 is often missing from modern OpenSSL builds, "
        "so HashCrypt carries a pure-Python RFC 1320 fallback."
    )


def slide_audit(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "05 · Audit logging", "Every completed search leaves a trace.")
    add_rect(slide, 0.65, 1.65, 6.0, 4.15, CARD, LINE, radius=0.05)
    db = slide.shapes.add_shape(
        MSO_SHAPE.CAN, Inches(0.9), Inches(1.9), Inches(0.8), Inches(1.05)
    )
    db.fill.solid()
    db.fill.fore_color.rgb = DEEP
    db.line.color.rgb = RED
    db.line.width = Pt(1)
    db.shadow.inherit = False
    add_text(slide, "SQLite", 0.82, 3.02, 1.0, 0.25, size=8, color=MUTED,
             align=PP_ALIGN.CENTER)
    add_text(slide, "crack_sessions", 2.0, 1.9, 4.2, 0.3,
             size=13, color=TEXT, bold=True)
    add_text(slide, "16 columns  ·  one row per completed search", 2.0, 2.22, 4.3, 0.25,
             size=8.8, color=RED)
    add_text(
        slide,
        "id · ts_utc · hash_algo · target_hash\n"
        "method · found · plaintext · attempts\n"
        "total_candidates · elapsed_sec · rate_hps · workers\n"
        "engine · wordlist · salt_used · user_note",
        2.0, 2.55, 4.35, 1.15, size=7.6, color=MUTED, font=MONO, spacing=1.15,
    )
    add_line(slide, 0.9, 3.78, 6.3, 3.78, LINE, 0.6)
    add_text(slide, "wordlist_stats", 2.0, 3.9, 4.2, 0.3,
             size=12, color=TEXT, bold=True)
    add_text(slide, "path · entries · bytes · last_used", 2.0, 4.2, 4.3, 0.25,
             size=8.0, color=MUTED, font=MONO)
    add_text(slide, "Indexes on target_hash and ts_utc support repeat-hash and chronological queries.",
             0.9, 4.6, 5.4, 0.4, size=8.6, color=MUTED, spacing=1.05)
    add_chip(slide, "parameterised SQL", 0.9, 5.15, w=1.75, h=0.3,
             fill=CARD2, line=LINE, color=TEXT, size=8.2)
    behaviours = [
        ("COMPLETED", "one row — found or exhausted", GREEN),
        ("PLAINTEXT", "stored in clear; the database is sensitive", GOLD),
        ("HISTORY", "found-only · algorithm · limit", RED),
        ("STATS", "sessions · success rate · best rate", ORANGE),
    ]
    for index, (title, body, color) in enumerate(behaviours):
        y = 1.65 + index * 0.96
        add_rect(slide, 7.0, y, 5.65, 0.82, CARD, LINE, radius=0.05)
        add_text(slide, title, 7.2, y + 0.14, 1.35, 0.25,
                 size=8.2, color=color, bold=True)
        add_text(slide, body, 8.6, y + 0.14, 3.9, 0.5, size=9.2, color=MUTED)
    add_rect(slide, 0.65, 5.95, 12.0, 0.58, CARD2, LINE, radius=0.04)
    add_rect(slide, 0.65, 5.95, 0.08, 0.58, RED)
    add_text(slide, "data/audit_log.db is gitignored; it contains recovered plaintexts — protect it.",
             0.9, 6.08, 11.5, 0.3, size=10.5, color=TEXT)
    add_footer(slide, 13)
    add_note(
        slide,
        "The audit trail turns a one-off crack into evidence. Every completed session, "
        "found or exhausted, writes one row to crack_sessions with sixteen columns: id, "
        "timestamp, algorithm, target, method, found flag, plaintext, attempts, total "
        "candidates, elapsed, rate, workers, engine, wordlist, salt and note. A second "
        "table caches wordlist metadata. History supports found-only, algorithm and limit "
        "filters; stats aggregates sessions, success rate and best observed rate. The "
        "database is excluded from version control because it stores recovered plaintexts "
        "in clear text, so the operator must protect it."
    )


def slide_interfaces(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "05 · Interfaces", "Two interfaces, one engine.")
    commands = [
        ("identify", "rank candidate algorithms"),
        ("gen", "reference digests for testing"),
        ("crack", "dictionary / brute force"),
        ("history", "filter the audit trail"),
        ("stats", "aggregate session statistics"),
        ("web", "launch the local dashboard"),
    ]
    for index, (command, body) in enumerate(commands):
        y = 1.68 + index * 0.47
        add_text(slide, f"hashcrypt {command}", 0.65, y, 2.15, 0.28,
                 size=9.8, color=RED, font=MONO, bold=True)
        add_text(slide, body, 2.9, y, 3.7, 0.28, size=9.5, color=MUTED)
    add_rect(slide, 0.65, 4.3, 6.0, 1.55, BLACK, LINE, radius=0.04)
    add_rect(slide, 0.65, 4.3, 0.06, 1.55, RED)
    add_text(slide, "$ hashcrypt crack 8621ff... -w common_passwords.txt",
             0.85, 4.43, 5.6, 0.24, size=7.8, color=GREEN, font=MONO)
    add_text(slide, "[✓] CRACKED → dragon", 0.85, 4.71, 5.6, 0.24,
             size=8.0, color=GOLD, font=MONO)
    add_text(slide, "ATTEMPTS 14 / 33  ·  4.1k h/s", 0.85, 4.99, 5.6, 0.24,
             size=8.0, color=TEXT, font=MONO)
    add_text(slide, "ENGINE threading × 1 — dictionary", 0.85, 5.27, 5.6, 0.24,
             size=8.0, color=TEXT, font=MONO)
    add_text(slide, "TTY-aware colour  ·  loopback dashboard  ·  single job",
             0.65, 6.2, 6.0, 0.3, size=9, color=DIM)
    add_rect(slide, 7.0, 1.55, 5.62, 3.5, CARD2, LINE, radius=0.04)
    pic = slide.shapes.add_picture(
        str(ASSETS / "dashboard_live.png"), Inches(7.1), Inches(1.65),
        width=Inches(5.42)
    )
    pic.line.color.rgb = LINE
    pic.line.width = Pt(0.75)
    pic._element.nvPicPr.cNvPr.set(
        "descr", "HashCrypt live session panel after a successful dictionary attack"
    )
    add_text(slide, "Figure 3  ·  Live session panel  ·  dictionary result",
             7.1, 4.6, 5.4, 0.25, size=8.2, color=DIM, italic=True)
    add_rect(slide, 7.0, 5.15, 5.62, 1.0, CARD, LINE, radius=0.04)
    add_text(slide, "DASHBOARD", 7.2, 5.27, 2.0, 0.22,
             size=8.2, color=RED, bold=True)
    add_text(slide, "5 JSON endpoints  ·  450 ms poll  ·  loopback only",
             7.2, 5.52, 5.2, 0.25, size=9.2, color=TEXT)
    add_text(slide, "identify · crack · stop · status · history",
             7.2, 5.8, 5.2, 0.22, size=8.2, color=MUTED, font=MONO)
    add_footer(slide, 14)
    add_note(
        slide,
        "There are two interfaces over the same engine. The CLI has six commands: "
        "identify, gen, crack, history, stats and web. It prints a fixed-width banner, "
        "TTY-aware colour, a live progress line and a framed result. The dashboard is "
        "optional Flask, bound to loopback, single-job and offline. It exposes five JSON "
        "endpoints, polls every 450 milliseconds and shows the latest 25 audit rows. The "
        "screenshot is the live session panel after a successful dictionary attack that "
        "recovered the demonstration password."
    )


def slide_use_cases(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "08.3 · Use cases", "Five ways the interfaces are used.")
    rows = [
        ["Use case", "Interface", "What it demonstrates"],
        ["Credential-hygiene audit", "CLI or dashboard",
         "Run approved fast hashes against a common-password list and keep the full attempt history."],
        ["Forensic triage", "CLI",
         "Identify an unknown digest before committing time to recovery; salted formats are flagged as identified-only."],
        ["Controlled lab exercise", "CLI",
         "Generate reference hashes with gen, confirm the ranking, then compare dictionary and brute force."],
        ["Incident-response verification", "CLI or dashboard",
         "Recompute a candidate digest, confirm the match, and preserve the session record as case evidence."],
        ["Interface comparison", "CLI + dashboard",
         "Run the same job through both interfaces; both call one engine and write the same audit row."],
    ]
    add_table(slide, rows, 0.65, 1.65, [2.8, 1.7, 7.5],
              row_h=0.72, header_h=0.4, size=8.6, header_size=8.2)
    add_text(slide, "All cases sit inside the documented scope: coursework, a controlled lab, or an assessment with written approval.",
             0.65, 5.85, 11.8, 0.3, size=9.2, color=MUTED, italic=True)
    add_footer(slide, 15)
    add_note(
        slide,
        "The report's use-cases subsection connects the interfaces to real work. A "
        "credential-hygiene audit uses either interface to test approved fast hashes "
        "against a common-password list and keeps the attempt history. Forensic triage "
        "uses the CLI to identify an unknown digest before committing time to recovery; "
        "bcrypt, Argon2 and other salted formats are flagged as identified-only. A "
        "controlled lab exercise uses gen to create reference hashes, checks the ranking, "
        "and compares dictionary with brute force. Incident-response verification "
        "recomputes a candidate digest and preserves the session record as evidence. The "
        "final case runs the same job through both interfaces to show that they share one "
        "engine and one audit row."
    )


def slide_installation(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "09 · Installation & usage", "From clone to first crack.")
    add_rect(slide, 0.65, 1.65, 5.9, 2.95, BLACK, LINE, radius=0.04)
    add_rect(slide, 0.65, 1.65, 0.06, 2.95, RED)
    add_text(slide, "INSTALL", 0.9, 1.8, 2.0, 0.22, size=8.2, color=RED, bold=True)
    install_lines = [
        "git clone https://github.com/MuadhElsayed/Hash-Cracker.git",
        "cd Hash-Cracker",
        "python3 -m venv .venv && source .venv/bin/activate",
        "python -m pip install -e .",
        'python -m pip install -e ".[web]"',
    ]
    for index, line in enumerate(install_lines):
        add_text(slide, line, 0.9, 2.15 + index * 0.42, 5.45, 0.26,
                 size=7.6, color=GREEN, font=MONO)
    add_rect(slide, 6.8, 1.65, 5.85, 3.55, BLACK, LINE, radius=0.04)
    add_rect(slide, 6.8, 1.65, 0.06, 3.55, ORANGE)
    add_text(slide, "QUICK START", 7.05, 1.8, 2.0, 0.22, size=8.2, color=ORANGE, bold=True)
    quick_lines = [
        "hashcrypt identify <hash>",
        "hashcrypt crack <hash> -w wordlists/common_passwords.txt -t 4",
        "hashcrypt crack <hash> -b abcxyz -l 1 6",
        "hashcrypt history --found-only --limit 20",
        "hashcrypt stats",
        "hashcrypt web --host 127.0.0.1 --port 5000",
    ]
    for index, line in enumerate(quick_lines):
        add_text(slide, line, 7.05, 2.15 + index * 0.47, 5.35, 0.26,
                 size=7.4, color=GREEN, font=MONO)
    add_rect(slide, 0.65, 5.55, 12.0, 0.95, CARD, LINE, radius=0.04)
    add_rect(slide, 0.65, 5.55, 0.08, 0.95, RED)
    add_text(slide, "REQUIREMENTS", 0.95, 5.67, 2.0, 0.22,
             size=8.2, color=RED, bold=True)
    add_text(slide, "Python 3.9+  ·  no third-party packages for the core  ·  Flask 2.3+ only for the dashboard",
             0.95, 5.9, 11.4, 0.25, size=9.2, color=TEXT)
    add_text(slide, "Windows uses py -m venv .venv and .\\.venv\\Scripts\\Activate.ps1; python -m hashcrypt works without the console script.",
             0.95, 6.15, 11.4, 0.25, size=8.5, color=MUTED)
    add_footer(slide, 16)
    add_note(
        slide,
        "The tool needs Python 3.9 or newer and no third-party packages for the core "
        "engine. Flask 2.3 or newer is needed only for the optional dashboard. The "
        "install sequence clones the repository, creates a virtual environment, and "
        "installs the package in editable mode; the web extra adds Flask. The quick "
        "start covers identification, a dictionary crack against the bundled 33-word "
        "list, a small brute-force run, history, stats and the loopback dashboard. On "
        "Windows the venv activation differs, but the commands are otherwise the same."
    )


def slide_testing(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "10 · Testing & evaluation", "45 checks, CI and five hands-on jobs.")
    add_text(slide, "5", 0.65, 1.65, 1.2, 1.1, size=60, color=GREEN, bold=True, spacing=0.8)
    add_text(slide, "demonstration jobs", 0.7, 2.78, 4.0, 0.3, size=12, color=TEXT, bold=True)
    add_text(slide, "Four dictionary runs and one brute-force run.", 0.7, 3.08, 4.5, 0.3,
             size=8.8, color=MUTED)
    add_rect(slide, 0.65, 3.55, 5.2, 2.15, CARD, LINE, radius=0.05)
    add_text(slide, "AUTOMATED", 0.88, 3.7, 2.0, 0.22, size=8.2, color=RED, bold=True)
    add_bullets(slide, [
        "tests/run_tests.py — 45 checks, no pytest",
        "13 dashboard API checks",
        "CI across Python 3.9 through 3.13",
        "Covers identification, engines, NTLM/MD4, storage",
        "Selenium UI test — 3 browser regressions",
    ], 0.88, 3.95, 4.7, 1.35, size=8.1, bullet_color=RED, spacing=2)
    cursor = 0.88
    for version in ["3.9", "3.10", "3.11", "3.12", "3.13"]:
        add_chip(slide, version, cursor, 5.25, w=0.92, h=0.26,
                 fill=CARD2, line=LINE, color=TEXT, size=7.6)
        cursor += 0.96
    rows = [
        ["#", "Algorithm", "Result", "Attempts"],
        ["1", "md5", "CRACKED → dragon", "14 / 33"],
        ["2", "md5", "CRACKED → 123456", "2 / 33"],
        ["3", "sha256", "not in list", "33 / 33"],
        ["4", "md5", "CRACKED → password", "23 / 33"],
        ["5", "sha256 brute", "CRACKED → zy", "701 / 702"],
    ]
    add_table(slide, rows, 6.1, 1.65, [0.5, 1.55, 3.25, 1.4],
              row_h=0.46, header_h=0.4, size=8.8, header_size=8.2)
    add_text(slide, "Job 3 is a true negative: “admin123” is in the list, “admin” is not.",
             0.65, 5.95, 11.8, 0.3, size=9.2, color=MUTED)
    add_text(slide, "All five targets were independently verified by recomputing each digest with hashlib.",
             0.65, 6.3, 11.8, 0.3, size=8.8, color=DIM, italic=True)
    add_footer(slide, 17)
    add_note(
        slide,
        "The project ships a self-contained test suite with no pytest dependency, now "
        "45 checks. It covers identification, both dictionary and brute-force paths, "
        "multiprocessing, salt handling, the NTLM/MD4 fallback and the SQLite audit "
        "store; 13 checks specifically exercise the dashboard API, including validation "
        "failures and the no-store cache policy. A separate Selenium test drives a real "
        "headless browser through the idle and fail-then-success result-panel sequences. "
        "CI runs the core suite across Python 3.9 through 3.13 on Ubuntu 24.04 with "
        "fail-fast disabled; the browser test is opt-in because it needs Chrome and "
        "chromedriver. The hands-on evaluation ran five jobs: three successful dictionary "
        "cracks, one brute-force crack, and one true negative. Job 3 targeted the SHA-256 "
        "digest of 'admin'; the bundled list contains 'admin123' but not 'admin', so a "
        "correct engine should report it as not found. Every target was recomputed with "
        "hashlib before submission."
    )


def slide_finding(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "10.3 · Finding & fix", "Found, reproduced, fixed, regression-tested.")
    add_chip(slide, "FIXED · LOW SEVERITY", 0.65, 1.65, w=2.15, h=0.3,
             fill=RGBColor(0x10, 0x2A, 0x20), line=GREEN, color=GREEN,
             size=8.0, bold=True)
    add_bullets(slide, [
        ("Root cause.", "Idle was treated as terminal; success appended without clearing the panel."),
        ("Reproduction.", "First load painted “not recovered”; fail-then-success stacked both messages."),
        ("Fix.", "Non-terminal guard, replaceChildren() before every terminal render, escaped output."),
        ("Coverage.", "13 dashboard API checks plus three Selenium browser regressions."),
        ("Engine was correct.", "The audit log and history always showed the right status and plaintext."),
    ], 0.65, 2.1, 5.55, 3.6, size=9.1, bullet_color=GREEN, spacing=7)
    add_rect(slide, 6.45, 1.65, 6.2, 3.6, CARD2, LINE, radius=0.04)
    pic = slide.shapes.add_picture(
        str(ASSETS / "dashboard_success_after_failure.png"), Inches(6.55), Inches(1.73),
        width=Inches(5.85)
    )
    pic.line.color.rgb = LINE
    pic.line.width = Pt(0.75)
    pic._element.nvPicPr.cNvPr.set(
        "descr", "Fixed dashboard after a failed job followed by a successful one, showing only the recovered password"
    )
    add_text(slide, "Figure 6  ·  after the fix: failure then success, only the password remains",
             6.55, 5.35, 6.0, 0.25, size=8.0, color=DIM, italic=True)
    add_rect(slide, 0.65, 5.95, 12.0, 0.58, CARD, LINE, radius=0.04)
    add_rect(slide, 0.65, 5.95, 0.08, 0.58, GREEN)
    add_text(slide, "A front-end presentation defect, fixed and covered by regression tests.",
             0.9, 6.08, 11.5, 0.3, size=11, color=TEXT, bold=True)
    add_footer(slide, 18)
    add_note(
        slide,
        "This is the one concrete defect found during the hands-on evaluation, and it is "
        "now fixed. On a freshly started server, the status endpoint returned state idle "
        "with no found key; the dashboard's polling loop only special-cased running, "
        "starting and stopping, so idle fell through to the terminal branch and painted "
        "'not recovered' before anything had been run. Separately, after a failed job, a "
        "successful job appended the new password to the panel without clearing the old "
        "message, so both appeared together. The engine result and the audit log were "
        "correct in every case. The fix adds an explicit terminal-state guard, treats "
        "idle as non-terminal, calls replaceChildren() before every terminal render, and "
        "escapes dynamic output. The dashboard API now rejects malformed threads, "
        "unsupported algorithms and missing wordlists, and the live endpoints are "
        "no-store. Coverage is 13 dashboard API checks plus three Selenium regressions; the "
        "screenshot shows the fixed fail-then-success state with only the recovered "
        "password visible."
    )


def slide_performance(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "11 · Performance", "Measured rates, not a benchmark.")
    stats = [
        ("5", "demonstration jobs", "four dictionary + one brute force"),
        ("1–34 ms", "per job", "33-word list or 702-candidate keyspace"),
        ("no baseline", "published throughput", "identical work varied by more than 10×"),
    ]
    for index, (number, label, detail) in enumerate(stats):
        x = 0.65 + index * 4.1
        add_rect(slide, x, 1.65, 3.85, 1.55, CARD, LINE, radius=0.05)
        add_text(slide, number, x + 0.2, 1.78, 3.4, 0.6,
                 size=26, color=RED, bold=True)
        add_text(slide, label, x + 0.2, 2.42, 3.4, 0.25,
                 size=9.2, color=TEXT, bold=True)
        add_text(slide, detail, x + 0.2, 2.7, 3.45, 0.35,
                 size=8.0, color=MUTED, spacing=1.0)
    add_text(slide, "WHY THESE NUMBERS ARE NOISE", 0.65, 3.55, 4.0, 0.22,
             size=8.2, color=DIM, bold=True)
    add_text(
        slide,
        "Every job finished in milliseconds, so interpreter start-up and thread-pool "
        "scheduling dominate. The same “crack dragon with md5” job measured 4,128 h/s "
        "with one worker and 139,240 h/s with four. These are observations, not a "
        "throughput claim.",
        0.65, 3.88, 11.8, 0.7, size=11, color=TEXT, spacing=1.12,
    )
    caveats = [
        ("Tiny workloads", "33 words or 702 candidates; no sustained hashing."),
        ("High variance", "Repeat runs of identical work differ by more than 10×."),
        ("No harness", "The project ships no benchmark script or baseline."),
    ]
    for index, (title, body) in enumerate(caveats):
        x = 0.65 + index * 4.1
        add_rect(slide, x, 4.75, 3.85, 1.0, CARD2, LINE, radius=0.05)
        add_text(slide, title, x + 0.18, 4.88, 3.5, 0.25,
                 size=9.2, color=ORANGE, bold=True)
        add_text(slide, body, x + 0.18, 5.16, 3.5, 0.5,
                 size=8.2, color=MUTED, spacing=1.03)
    add_rect(slide, 0.65, 6.0, 12.0, 0.55, CARD, LINE, radius=0.04)
    add_rect(slide, 0.65, 6.0, 0.08, 0.55, RED)
    add_text(slide, "A meaningful baseline needs seconds-long runs and an explicit threads-vs-processes comparison.",
             0.9, 6.12, 11.5, 0.3, size=10.2, color=TEXT)
    add_footer(slide, 19)
    add_note(
        slide,
        "These are observations, not a benchmark. The five demonstration jobs reported "
        "rates from roughly 200 to 76,000 hashes per second in the deterministic "
        "single-worker runs, but every job finished in at most a few dozen milliseconds "
        "against a 33-word list or a 702-candidate keyspace. That is far too little work "
        "to amortise interpreter start-up and thread-pool scheduling. The same 'crack "
        "dragon with md5' job measured 4,128 h/s with one worker and 139,240 h/s with "
        "four, a spread dominated by pool overhead rather than by the interfaces them-"
        "selves. A meaningful measurement would need a multi-second run and an explicit "
        "threads-versus-processes comparison. The project does not currently ship a "
        "benchmark harness or published numbers, which the report lists as a "
        "documentation gap rather than a correctness issue."
    )


def slide_security(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "12 · Security & legal", "Dual-use capability, explicit boundaries.")
    add_rect(slide, 0.65, 1.65, 5.7, 4.1, CARD, LINE, radius=0.05)
    add_text(slide, "SECURITY POSTURE", 0.9, 1.85, 3.0, 0.25,
             size=8.8, color=RED, bold=True)
    add_bullets(slide, [
        ("Dual-use by design.", "A credential-auditing tool and a credential-attack tool are the same program."),
        ("No production password storage.", "MD5, SHA, BLAKE2 and NTLM are fast, unsalted hashes."),
        ("No dashboard authentication.", "Loopback only, one job at a time, no access-control layer."),
        ("Sensitive audit data.", "SQLite can hold recovered plaintexts; it is gitignored."),
        ("Legal scope.", "Written approval and documented scope before any use beyond a personal lab."),
    ], 0.9, 2.2, 5.0, 3.3, size=9.2, bullet_color=RED, spacing=7)
    add_rect(slide, 6.7, 1.65, 5.95, 4.1, CARD2, LINE, radius=0.05)
    add_text(slide, "OPERATOR CHECKLIST", 6.95, 1.85, 3.0, 0.25,
             size=8.8, color=GREEN, bold=True)
    checks = [
        "Scope: digests, systems, time window",
        "Permission: written approval on file",
        "Lawful basis: applicable rules identified",
        "Isolation: controlled host, loopback only",
        "Data: classified, encrypted, access-limited",
        "Retention: period and deletion method agreed",
        "Closure: database, exports and shell history wiped",
    ]
    for index, item in enumerate(checks):
        y = 2.2 + index * 0.48
        add_rect(slide, 6.95, y + 0.04, 0.12, 0.12, GREEN, None, radius=0.1)
        add_text(slide, item, 7.2, y, 5.1, 0.3, size=9.2, color=TEXT)
    add_rect(slide, 0.65, 5.95, 12.0, 0.58, CARD2, LINE, radius=0.04)
    add_rect(slide, 0.65, 5.95, 0.08, 0.58, RED)
    add_text(slide, "The audit database is evidence: encrypt it, restrict it, delete it at closure.",
             0.9, 6.08, 11.5, 0.3, size=10.5, color=TEXT)
    add_footer(slide, 20)
    add_note(
        slide,
        "HashCrypt is dual-use by design: auditing and attacking are mechanically the "
        "same program. The report's boundaries are explicit. The engine searches only "
        "fast, unsalted general-purpose hashes, not password-hashing schemes, so it must "
        "never be used to store production passwords. The dashboard has no "
        "authentication and handles one job at a time, so it must stay bound to "
        "127.0.0.1. The audit database can contain recovered plaintexts in clear text; "
        "it is correctly excluded from version control, and the operator is responsible "
        "for its permissions and secure deletion. Legal scope is the final boundary: "
        "use against a hash the operator does not own or have written approval to test "
        "is unlawful in most jurisdictions."
    )


def slide_limits(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "13 · Limitations", "Honest limits, clear next steps.")
    add_rect(slide, 0.65, 1.65, 5.9, 4.05, CARD, LINE, radius=0.05)
    add_text(slide, "TODAY", 0.9, 1.85, 2.0, 0.25, size=8.8, color=DIM, bold=True)
    add_bullets(slide, [
        "No salted-format recovery: bcrypt, scrypt, Argon2 and PBKDF2 are identified only.",
        "No GPU acceleration; every algorithm runs on the CPU through hashlib.",
        "Dictionary mode loads the full wordlist and de-duplicates it through a set.",
        "The browser regression test is opt-in; CI does not provision Chrome yet.",
        "No published performance baseline for either back end.",
        "--salt supports a fixed prepend or append string only.",
    ], 0.9, 2.2, 5.2, 3.2, size=9.2, bullet_color=DIM, spacing=6)
    add_rect(slide, 6.75, 1.65, 5.9, 4.05, CARD2, LINE, radius=0.05)
    add_text(slide, "NEXT", 7.0, 1.85, 2.0, 0.25, size=8.8, color=RED, bold=True)
    add_bullets(slide, [
        "Add bcrypt and other salted formats to the engine.",
        "GPU backend behind the same result contract.",
        "Stream large wordlists instead of loading them fully.",
        "Run the Selenium regression in CI with headless Chrome.",
        "Benchmark harness and a published performance baseline.",
        "Real KDF salt handling rather than fixed concatenation.",
    ], 7.0, 2.2, 5.2, 3.2, size=9.2, bullet_color=RED, spacing=6)
    add_text(slide, "The reference path stays small enough to inspect; scale is future work.",
             0.65, 6.05, 11.8, 0.3, size=11, color=MUTED, italic=True)
    add_footer(slide, 21)
    add_note(
        slide,
        "The limitations are stated plainly. The engine cannot search salted formats: "
        "bcrypt, scrypt, Argon2 and PBKDF2 are identified but not cracked. There is no "
        "GPU acceleration, so throughput stays in the CPU class. Dictionary mode loads "
        "the full wordlist into memory and de-duplicates it with a set, which will not "
        "scale to multi-gigabyte lists. The dashboard state defect is fixed, but its "
        "Selenium regression is opt-in because CI does not provision Chrome yet. There "
        "is no published performance baseline. The salt option models simple "
        "concatenation, not a real KDF. The next steps map one-to-one onto those gaps."
    )


def slide_conclusion(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "14 · Conclusion", "What the review found.")
    items = [
        ("01", "One engine, two interfaces, one audit log — no behavioural drift."),
        ("02", "Ranked identification represents genuine ambiguity honestly."),
        ("03", "Arithmetic keyspace partitioning avoids duplicate work."),
        ("04", "NTLM degrades gracefully without MD4; dashboard defect found, fixed and tested."),
    ]
    for index, (number, text) in enumerate(items):
        col, row = index % 2, index // 2
        x = 0.65 + col * 6.1
        y = 1.65 + row * 1.8
        add_rect(slide, x, y, 5.85, 1.6, CARD, LINE, radius=0.05)
        add_text(slide, number, x + 0.2, y + 0.2, 0.6, 0.35,
                 size=15, color=RED, bold=True)
        add_text(slide, text, x + 0.85, y + 0.22, 4.7, 1.1,
                 size=12.5, color=TEXT, bold=True, spacing=1.05)
    add_text(slide, "A solid, honestly-scoped teaching and lab tool.",
             0.65, 5.45, 11.8, 0.45, size=17, color=MUTED, italic=True,
             align=PP_ALIGN.CENTER)
    add_text(slide, "The dashboard defect is fixed; salted-format support remains the main gap.",
             0.65, 5.95, 11.8, 0.35, size=10.5, color=DIM,
             align=PP_ALIGN.CENTER)
    add_footer(slide, 22)
    add_note(
        slide,
        "The conclusion is positive but measured. HashCrypt has a coherent internal "
        "architecture: one engine, two interfaces, one audit log, and no behavioural "
        "drift because both interfaces call the same functions. Its identification "
        "heuristics represent ambiguity as a ranked list rather than a false single "
        "answer. Its brute-force engine partitions a keyspace arithmetically rather than "
        "materialising it. NTLM support degrades gracefully on OpenSSL builds without "
        "MD4. Hands-on testing confirmed all of that and surfaced one reproducible "
        "front-end defect, which has now been fixed and covered by API and browser "
        "regression tests. Salted-format support remains the main functional gap."
    )


def slide_references(prs):
    slide = new_slide(prs)
    add_kicker_title(slide, "15 · References", "Sources and further reading.")
    left = (
        "1.  Tchórzewski, J. and Jakóbik, A. (2019). “Theoretical and Experimental "
        "Analysis of Cryptographic Hash Functions.” Journal of Telecommunications and "
        "Information Technology, no. 1. DOI: 10.26636/jtit.2019.128018.\n\n"
        "2.  Speirs, W. R. II (2007). “Dynamic Cryptographic Hash Functions.” CERIAS "
        "Tech Report 2007-20, Purdue University.\n\n"
        "3.  “The Evaluation Report of SHA-256 Crypt Analysis Hash Function.” IEEE "
        "Xplore, document 5076920."
    )
    right = (
        "4.  “A Comprehensive Study of Cryptographic Hash Functions.” ResearchGate, "
        "publication 381639930.\n\n"
        "5.  Rivest, R. (1992). “The MD4 Message-Digest Algorithm.” RFC 1320 / RFC "
        "6149. Referenced directly by HashCrypt's pure-Python MD4 fallback.\n\n"
        "6.  HashCrypt project README and source code (v2.1.0), supplied for this "
        "review; MIT License."
    )
    add_text(slide, left, 0.65, 1.7, 5.75, 4.0, size=8.2, color=MUTED, spacing=1.15)
    add_text(slide, right, 6.75, 1.7, 5.75, 4.0, size=8.2, color=MUTED, spacing=1.15)
    add_rect(slide, 0.65, 5.65, 12.0, 0.75, CARD, LINE, radius=0.04)
    add_rect(slide, 0.65, 5.65, 0.08, 0.75, RED)
    add_text(slide, "Appendix A — CLI command reference  ·  Appendix B — audit database schema",
             0.95, 5.78, 11.3, 0.25, size=10, color=TEXT, bold=True)
    add_text(slide, "Both appendices are reproduced in full in the written report.",
             0.95, 6.05, 11.3, 0.25, size=8.5, color=MUTED)
    add_footer(slide, 23)
    add_note(
        slide,
        "The report cites six sources. Tchórzewski and Jakóbik provide an empirical "
        "baseline for hash behaviour; Speirs contrasts parameterised hash functions with "
        "the fixed-cost family HashCrypt can search; the IEEE evaluation covers SHA-256 "
        "resistance; the ResearchGate survey maps the broader family onto HashCrypt's "
        "algorithm registry; RFC 1320 documents the MD4 fallback; and the project's own "
        "README and source are the primary subject. The full CLI and schema references "
        "are in the written report's appendices."
    )


def slide_questions(prs):
    slide = new_slide(prs)
    add_text(slide, "?", 10.2, 0.6, 3.0, 2.5, size=190,
             color=RGBColor(0x2A, 0x11, 0x14), bold=True, align=PP_ALIGN.RIGHT)
    add_text(slide, "Q&A  ·  TECHNICAL REPORT", 0.8, 1.35, 6.0, 0.3,
             size=9, color=RED, bold=True)
    add_text(slide, "Questions & Discussion", 0.8, 1.7, 9.2, 1.0,
             size=40, color=TEXT, bold=True, spacing=0.9)
    add_rect(slide, 0.84, 2.95, 2.2, 0.055, RED)
    add_text(slide, "Three threads worth pulling:", 0.8, 3.3, 5.0, 0.3,
             size=11, color=MUTED, italic=True)
    prompts = [
        "What would salted-format support (bcrypt, Argon2) require?",
        "Where would a GPU backend fit behind the same result contract?",
        "How should the dashboard be hardened for shared use?",
    ]
    for index, prompt in enumerate(prompts):
        y = 3.75 + index * 0.55
        add_text(slide, f"0{index + 1}", 0.8, y, 0.45, 0.25,
                 size=9, color=RED, bold=True)
        add_text(slide, prompt, 1.3, y - 0.02, 6.4, 0.35,
                 size=10, color=TEXT)
    add_line(slide, 0.8, 5.65, 8.5, 5.65, LINE, 0.6)
    add_text(slide, "github.com/MuadhElsayed/Hash-Cracker", 0.8, 5.8,
             7.0, 0.3, size=9.5, color=MUTED, font=MONO)
    add_text(slide, "HashCrypt 2.1.0  ·  main  ·  MIT licence",
             0.8, 6.15, 7.0, 0.3, size=9, color=DIM)
    add_text(slide, "Thank you.", 0.8, 6.65, 4.0, 0.35,
             size=14, color=TEXT, bold=True)
    if QR_FILE.exists():
        add_rect(slide, 9.75, 4.15, 2.45, 2.55, TEXT, None, radius=0.04)
        slide.shapes.add_picture(str(QR_FILE), Inches(9.93), Inches(4.33),
                                 width=Inches(2.08))
        add_text(slide, "Scan for the repository", 9.85, 6.45, 2.25, 0.2,
                 size=7.5, color=DEEP, align=PP_ALIGN.CENTER)
    add_footer(slide, 24)
    add_note(
        slide,
        "Thank you. I will take questions on the design, the evaluation or the security "
        "boundaries. Three useful threads are salted-format support, GPU acceleration and "
        "dashboard hardening. The repository and the written report are the references; "
        "the report contains the full schema, CLI reference and source details."
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def make_qr() -> None:
    try:
        import qrcode
    except ImportError:
        return
    qr = qrcode.QRCode(box_size=12, border=2)
    qr.add_data(REPO)
    qr.make(fit=True)
    image = qr.make_image(fill_color="#0F0708", back_color="#F5E9E6")
    image.save(QR_FILE)


def main() -> None:
    make_qr()
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "HashCrypt — Technical Report"
    prs.core_properties.author = "Team E DEPI"
    prs.core_properties.subject = (
        "Hash identification and password-auditing toolkit: design, implementation, "
        "evaluation and security posture"
    )
    prs.core_properties.keywords = (
        "hash identification, password auditing, Python, SQLite, Flask, concurrency"
    )
    prs.core_properties.comments = (
        "24-slide technical-report deck aligned with HashCrypt 2.1.0 main, "
        "including the dashboard finding and fix."
    )

    slide_cover(prs)
    slide_contents(prs)
    slide_document_info(prs)
    slide_abstract(prs)
    slide_introduction(prs)
    slide_background(prs)
    slide_system(prs)
    slide_project_layout(prs)
    slide_identification(prs)
    slide_coverage(prs)
    slide_engine(prs)
    slide_concurrency(prs)
    slide_audit(prs)
    slide_interfaces(prs)
    slide_use_cases(prs)
    slide_installation(prs)
    slide_testing(prs)
    slide_finding(prs)
    slide_performance(prs)
    slide_security(prs)
    slide_limits(prs)
    slide_conclusion(prs)
    slide_references(prs)
    slide_questions(prs)

    prs.save(str(OUTPUT))
    print(f"wrote {OUTPUT} ({len(prs.slides)} slides, "
          f"{OUTPUT.stat().st_size / 1024:.0f} KiB)")


if __name__ == "__main__":
    main()
