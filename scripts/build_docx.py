#!/usr/bin/env python3
"""Конвертує markdown-документи docs/*.md у Word (.docx).

Для docs/result-report.md перший блок «## Титульна сторінка» рендериться як
окрема титульна сторінка. Інші документи конвертуються без титульної сторінки.

Використання:
    python scripts/build_docx.py                 # усі документи -> docs/word/
    python scripts/build_docx.py docs/result-report.md docs/result-report.docx
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "Times New Roman"
MONO = "Consolas"
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
BARE_URL_RE = re.compile(r"(?<![(\[<])(https?://[^\s<>)\]]+)")
INLINE_RE = re.compile(
    r"(\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\)|<https?://[^>]+>|\*[^*\n]+\*)"
)


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def add_hyperlink(paragraph, url: str, text: str, size: float | None = None):
    part = paragraph.part
    r_id = part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    r_pr.append(color)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    r_pr.append(u)
    if size:
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), str(int(size * 2)))
        r_pr.append(sz)
    run.append(r_pr)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    run.append(t)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def add_inline(paragraph, text: str, size: float | None = None, bold: bool = False, italic: bool = False):
    pos = 0
    for m in INLINE_RE.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos:m.start()])
            r.font.name = FONT
            r.bold = bold
            r.italic = italic
            if size:
                r.font.size = Pt(size)
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            r = paragraph.add_run(tok[2:-2])
            r.font.name = FONT
            r.bold = True
            r.italic = italic
            if size:
                r.font.size = Pt(size)
        elif tok.startswith("`") and tok.endswith("`") and len(tok) > 2:
            r = paragraph.add_run(tok[1:-1])
            r.font.name = MONO
            r.bold = bold
            r.italic = italic
            r.font.size = Pt((size or 12) - 2)
        elif tok.startswith("[") and "](" in tok:
            mm = LINK_RE.match(tok)
            if mm:
                add_hyperlink(paragraph, mm.group(2), mm.group(1), size=(size or 12) - 1)
            else:
                r = paragraph.add_run(tok)
                r.font.name = FONT
        elif tok.startswith("<http"):
            add_hyperlink(paragraph, tok[1:-1], tok[1:-1], size=(size or 12) - 1)
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            r = paragraph.add_run(tok[1:-1])
            r.font.name = FONT
            r.italic = True
            r.bold = bold
            if size:
                r.font.size = Pt(size)
        else:
            r = paragraph.add_run(tok)
            r.font.name = FONT
            r.bold = bold
            r.italic = italic
            if size:
                r.font.size = Pt(size)
        pos = m.end()
    if pos < len(text):
        # bare URLs у залишку
        rest = text[pos:]
        last = 0
        for bm in BARE_URL_RE.finditer(rest):
            if bm.start() > last:
                r = paragraph.add_run(rest[last:bm.start()])
                r.font.name = FONT
                r.bold = bold
                r.italic = italic
                if size:
                    r.font.size = Pt(size)
            add_hyperlink(paragraph, bm.group(1), bm.group(1), size=(size or 12) - 1)
            last = bm.end()
        if last < len(rest):
            r = paragraph.add_run(rest[last:])
            r.font.name = FONT
            r.bold = bold
            r.italic = italic
            if size:
                r.font.size = Pt(size)


def setup_document() -> Document:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(3)
    sec.right_margin = Cm(1.5)
    sec.top_margin = Cm(2)
    sec.bottom_margin = Cm(2)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(12)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    pf = normal.paragraph_format
    pf.line_spacing = 1.15
    pf.space_after = Pt(6)

    for name, size in (("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12.5)):
        st = doc.styles[name]
        st.font.name = FONT
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = RGBColor(0, 0, 0)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        st.paragraph_format.space_before = Pt(12)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.keep_with_next = True
    return doc


def render_title_page(doc: Document, lines: list[str]) -> None:
    lines = [l.rstrip() for l in lines if l.strip() != ""]
    # Знаходимо блок «Виконав:» і останній рядок (місто/рік)
    idx = next((i for i, l in enumerate(lines) if l.strip().lower().startswith("виконав")), len(lines))
    top = lines[:idx]
    signer = lines[idx:-1] if idx < len(lines) else []
    city = lines[-1] if idx < len(lines) else ""

    def centered(text: str, bold: bool = False, size: float = 14, space_after: float = 6):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(space_after)
        r = p.add_run(text)
        r.font.name = FONT
        r.font.size = Pt(size)
        r.bold = bold
        return p

    for i, line in enumerate(top):
        s = line.strip()
        if s.startswith("на тему "):
            centered("на тему", size=14, space_after=2)
            centered(s[len("на тему "):], bold=True, size=14)
        elif s.startswith("з навчальної дисципліни"):
            centered(s, size=14)
        elif i < 2:
            centered(s, bold=True, size=14, space_after=2)
        elif s.startswith("Семінар"):
            doc.add_paragraph()
            centered(s, bold=True, size=14)
        else:
            centered(s, size=14)

    doc.add_paragraph()
    for i, line in enumerate(signer):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.right_indent = Cm(1.5)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(line.strip())
        r.font.name = FONT
        r.font.size = Pt(13)

    for _ in range(7):
        doc.add_paragraph()
    if city:
        centered(city.strip(), size=14)

    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def render_table(doc: Document, rows: list[list[str]]) -> None:
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    for ri, row in enumerate(rows):
        for ci in range(ncols):
            cell = table.cell(ri, ci)
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            val = row[ci] if ci < len(row) else ""
            add_inline(p, val, size=9, bold=(ri == 0))
            if ri == 0:
                set_cell_shading(cell, "E7E6E6")
    doc.add_paragraph()


def render_markdown(doc: Document, text: str) -> None:
    lines = text.splitlines()
    i = 0
    n = len(lines)
    para_buf: list[str] = []

    def flush_para():
        nonlocal para_buf
        if para_buf:
            joined = " ".join(s.strip() for s in para_buf)
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            add_inline(p, joined)
            para_buf = []

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            flush_para()
            i += 1
            code_lines = []
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            for cl in code_lines:
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.5)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                r = p.add_run(cl if cl else " ")
                r.font.name = MONO
                r.font.size = Pt(9)
            continue

        if not stripped:
            flush_para()
            i += 1
            continue

        if stripped.startswith("|"):
            flush_para()
            tbl = []
            while i < n and lines[i].strip().startswith("|"):
                row_line = lines[i].strip()
                if re.match(r"^\|[\s:|-]+\|?$", row_line):
                    i += 1
                    continue
                cells = [c.strip() for c in row_line.strip("|").split("|")]
                tbl.append(cells)
                i += 1
            render_table(doc, tbl)
            continue

        if stripped.startswith("#"):
            flush_para()
            m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
            if m:
                level = min(len(m.group(1)), 3)
                p = doc.add_heading(level=level)
                add_inline(p, m.group(2))
                i += 1
                continue

        if re.match(r"^---+$", stripped):
            flush_para()
            i += 1
            continue

        if stripped.startswith(">"):
            flush_para()
            q_lines = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip()[1:].strip())
                i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.75)
            add_inline(p, " ".join(q_lines), size=11, italic=True)
            for r in p.runs:
                r.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
            continue

        img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$", stripped)
        if img:
            flush_para()
            alt, path = img.group(1), img.group(2)
            img_path = Path(path)
            if not img_path.is_absolute():
                img_path = Path.cwd() / img_path
            if img_path.is_file():
                doc.add_picture(str(img_path), width=Cm(15))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(12)
                p.paragraph_format.space_after = Pt(12)
                r = p.add_run(f"[Місце для скріншота: {alt} ({path})]")
                r.font.name = FONT
                r.font.size = Pt(11)
                r.italic = True
                r.font.color.rgb = RGBColor(0x80, 0x80, 0x80)
            i += 1
            continue

        if re.match(r"^[-*]\s+", stripped):
            flush_para()
            while i < n and re.match(r"^[-*]\s+", lines[i].strip()):
                item = re.sub(r"^[-*]\s+", "", lines[i].strip())
                p = doc.add_paragraph(style="List Bullet")
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                add_inline(p, item)
                i += 1
            continue

        if re.match(r"^\d+\.\s+", stripped):
            flush_para()
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                item = lines[i].strip()
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.75)
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                add_inline(p, item)
                i += 1
            continue

        para_buf.append(stripped)
        i += 1

    flush_para()


def extract_title_page(text: str) -> tuple[str | None, str]:
    """Витягує блок «## Титульна сторінка» з code fence і прибирає його з тексту."""
    m = re.search(
        r"^##\s+Титульна сторінка[^\n]*\n+\s*```[^\n]*\n(.*?)\n\s*```\s*\n(?:---\s*\n)?",
        text,
        re.S | re.M,
    )
    if not m:
        return None, text
    block = m.group(1)
    cleaned = text[: m.start()] + text[m.end():]
    return block, cleaned


def build_markdown_docx(md_path: Path, out_path: Path) -> None:
    text = md_path.read_text(encoding="utf-8")
    title_block, body = extract_title_page(text)
    doc = setup_document()
    if title_block:
        render_title_page(doc, title_block.splitlines())
    render_markdown(doc, body)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))


def build_risk_register_docx(csv_path: Path, out_path: Path) -> None:
    doc = setup_document()
    p = doc.add_heading(level=1)
    add_inline(p, "Реєстр ризиків (R1–R7)")
    with csv_path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    render_table(doc, rows)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))


def main() -> int:
    root = Path.cwd()
    docs_dir = root / "docs"
    out_dir = docs_dir / "word"
    if len(sys.argv) == 3:
        build_markdown_docx(Path(sys.argv[1]), Path(sys.argv[2]))
        print("OK", sys.argv[2])
        return 0
    targets = [
        "result-report.md",
        "requirements-security.md",
        "threat-model.md",
        "sast-process.md",
        "dast-process.md",
        "audit-report.md",
    ]
    for name in targets:
        src = docs_dir / name
        if not src.is_file():
            print("SKIP (missing)", src)
            continue
        out = out_dir / (src.stem + ".docx")
        build_markdown_docx(src, out)
        print("OK", out.relative_to(root))
    csv_src = docs_dir / "risk-register.csv"
    if csv_src.is_file():
        out = out_dir / "risk-register.docx"
        build_risk_register_docx(csv_src, out)
        print("OK", out.relative_to(root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
