"""Build the bilingual proposal DOCX (Vietnamese, then English) from the two Markdown files.

Run from the repo root:
    uv run --no-project --with python-docx python docs/proposal/build_docx.py <output.docx>

Handles only the Markdown these two files use: headings, paragraphs, quotes, nested lists,
tables, fenced code, and inline bold, italic and code.
"""

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
FONT, MONO = "Arial", "Consolas"
NAVY, GREY = RGBColor(0x12, 0x35, 0x5B), RGBColor(0x55, 0x5F, 0x6B)
WIDTH_CM = 17.0
INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|(?<![\*\\])\*[^*\s][^*]*?\*(?!\*))")
ITEM = re.compile(r"^(\s*)(-|\d+\.)\s+(.*)$")


def set_font(style, name: str, size: float) -> None:
    style.font.name = name
    style.font.size = Pt(size)
    fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
    for attribute in list(fonts.attrib):
        if attribute.endswith("Theme"):
            del fonts.attrib[attribute]
    for slot in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(slot), name)


def element(tag: str, **attributes: str):
    node = OxmlElement(tag)
    for key, value in attributes.items():
        node.set(qn(f"w:{key}"), value)
    return node


def add_inline(paragraph, text: str, *, bold: bool = False) -> None:
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**"):
            add_inline(paragraph, part[2:-2], bold=True)
            continue
        if part.startswith("`"):
            run = paragraph.add_run(part[1:-1])
            run.font.name = MONO
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            run = paragraph.add_run(part[1:-1])
            run.italic = True
        else:
            run = paragraph.add_run(part.replace("\\*", "*"))
        run.bold = bold or None


def add_table(document, lines: list[str]) -> None:
    rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines]
    header, body = rows[0], rows[2:]
    if any(len(row) != len(header) for row in body):
        raise ValueError(f"uneven table: {header}")
    columns = list(zip(header, *body, strict=True))
    # Every column fits its longest word; the rest of the width follows text length.
    floors = [
        0.6 + 0.2 * max(len(word) for text in column for word in text.replace("*", "").split())
        for column in columns
    ]
    weights = [min(max(map(len, column)), 90) for column in columns]
    spare = max(WIDTH_CM - sum(floors), 0)
    widths = [
        floor + spare * weight / sum(weights)
        for floor, weight in zip(floors, weights, strict=True)
    ]
    table = document.add_table(rows=0, cols=len(header), style="Table Grid")
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for index, row in enumerate([header, *body]):
        cells = table.add_row().cells
        for cell, text, width in zip(cells, row, widths, strict=True):
            cell.width = Cm(width)
            paragraph = cell.paragraphs[0]
            paragraph.style = document.styles["Table Text"]
            # Keep the header with the first rows so it never ends a page alone.
            paragraph.paragraph_format.keep_with_next = index < min(2, len(body))
            add_inline(paragraph, text, bold=index == 0)
            if index == 0:
                cell._tc.get_or_add_tcPr().append(
                    element("w:shd", val="clear", color="auto", fill="E3ECF5")
                )
        properties = table.rows[index]._tr.get_or_add_trPr()
        properties.append(element("w:cantSplit"))
        if index == 0:
            properties.append(element("w:tblHeader"))
    document.add_paragraph().paragraph_format.space_after = Pt(2)


def add_markdown(document, source: str) -> None:
    lines = source.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
        elif stripped.startswith("```"):
            i += 1
            code = []
            while not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            document.add_paragraph("\n".join(code), style="Code Block")
        elif stripped.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            add_table(document, block)
        elif stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            add_inline(document.add_heading(level=level), stripped[level:].strip())
            i += 1
        elif stripped.startswith(">"):
            add_inline(document.add_paragraph(style="Summary"), stripped[1:].strip())
            i += 1
        elif match := ITEM.match(line):
            depth = min(len(match[1]) // 2, 2)
            # Real numbers are kept as text so both languages restart at 1.
            marker = "•" if match[2] == "-" else match[2]
            paragraph = document.add_paragraph(style="List Text")
            paragraph.paragraph_format.left_indent = Cm(0.7 + 0.6 * depth)
            paragraph.paragraph_format.tab_stops.add_tab_stop(Cm(0.7 + 0.6 * depth))
            add_inline(paragraph, f"{marker}\t{match[3]}")
            i += 1
        else:
            add_inline(document.add_paragraph(), stripped)
            i += 1


def add_page_number(section) -> None:
    paragraph = section.footer.paragraphs[0]
    paragraph.alignment = 1
    paragraph.add_run("BidNexus AI · ").font.size = Pt(8)
    run = paragraph.add_run()
    run.font.size = Pt(8)
    for kind in ("begin", None, "end"):
        if kind:
            run._r.append(element("w:fldChar", fldCharType=kind))
        else:
            instruction = element("w:instrText")
            instruction.text = "PAGE"
            run._r.append(instruction)


def build(output: Path) -> None:
    document = Document()
    section = document.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.left_margin = section.right_margin = Cm(2)
    section.top_margin = section.bottom_margin = Cm(1.8)
    add_page_number(section)

    styles = document.styles
    set_font(styles["Normal"], FONT, 10.5)
    styles["Normal"].paragraph_format.space_after = Pt(6)
    styles["Normal"].paragraph_format.line_spacing = 1.12
    for level, size in ((1, 19), (2, 14.5), (3, 11.5)):
        style = styles[f"Heading {level}"]
        set_font(style, FONT, size)
        style.font.color.rgb = NAVY
        style.font.bold = True
        style.paragraph_format.space_before = Pt({1: 0, 2: 16, 3: 10}[level])
        style.paragraph_format.space_after = Pt(5)
        style.paragraph_format.keep_with_next = True
    for name, font, size in (
        ("Table Text", FONT, 9), ("Code Block", MONO, 7.5),
        ("Summary", FONT, 10.5), ("List Text", FONT, 10.5),
    ):
        style = styles.add_style(name, 1)
        style.base_style = styles["Normal"]
        set_font(style, font, size)
    styles["Table Text"].paragraph_format.space_after = Pt(1)
    styles["Table Text"].paragraph_format.line_spacing = 1.0
    styles["Code Block"].paragraph_format.line_spacing = 1.0
    styles["List Text"].paragraph_format.first_line_indent = Cm(-0.5)
    styles["List Text"].paragraph_format.space_after = Pt(3)
    summary = styles["Summary"]
    summary.paragraph_format.left_indent = Cm(0.4)
    summary.font.color.rgb = GREY
    borders = element("w:pBdr")
    borders.append(element("w:left", val="single", sz="18", space="8", color="12355B"))
    summary.element.get_or_add_pPr().append(borders)

    for index, name in enumerate(("proposal.vi.md", "proposal.en.md")):
        if index:
            document.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        add_markdown(document, (HERE / name).read_text(encoding="utf-8"))
    document.core_properties.title = "BidNexus AI · Proposal"
    document.core_properties.author = "BidNexus AI"
    output.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(output))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    build(Path(sys.argv[1]))
