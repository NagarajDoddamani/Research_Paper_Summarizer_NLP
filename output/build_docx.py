"""Populate the supplied IEEE Word template from research_paper.md.

The source template uses Strict OOXML, so this small standard-library builder
edits the WordprocessingML package directly and retains its styles, numbering,
page size, margins, and footer without adding a new project dependency.
"""
from __future__ import annotations

import copy
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "IEEE-Conference-Template-2026.docx"
MARKDOWN = Path(__file__).with_name("research_paper.md")
OUTPUT = Path(__file__).with_name("research_paper.docx")
FIGURE = Path(__file__).with_name("system_architecture.png")
MEDIA_PART = "word/media/system_architecture.png"

W_URI = "http://purl.oclc.org/ooxml/wordprocessingml/main"
XML_URI = "http://www.w3.org/XML/1998/namespace"
DC_URI = "http://purl.org/dc/elements/1.1/"
REL_URI = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_URI = "http://schemas.openxmlformats.org/package/2006/content-types"
WP_URI = "http://purl.oclc.org/ooxml/drawingml/wordprocessingDrawing"
A_URI = "http://purl.oclc.org/ooxml/drawingml/main"
PIC_URI = "http://purl.oclc.org/ooxml/drawingml/picture"
OFFICE_REL_URI = "http://purl.oclc.org/ooxml/officeDocument/relationships"
NS = {"w": W_URI}
ET.register_namespace("w", W_URI)
ET.register_namespace("r", "http://purl.oclc.org/ooxml/officeDocument/relationships")
ET.register_namespace("a", "http://purl.oclc.org/ooxml/drawingml/main")
ET.register_namespace("wp", WP_URI)
ET.register_namespace("pic", PIC_URI)


def tag(name: str) -> str:
    return f"{{{W_URI}}}{name}"


def clean_inline(text: str) -> str:
    text = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", text)
    text = text.replace("**", "").replace("`", "")
    text = text.replace("\\(", "").replace("\\)", "")
    text = text.replace("\\[", "").replace("\\]", "")
    text = text.replace(r"S_{\mathrm{TFIDF}}", "S_TFIDF")
    text = text.replace(r"\frac{W(S)}{W(D)}", "W(S) / W(D)")
    text = text.replace(r"\sum_j", "Σ_j").replace(r"\mathrm", "")
    text = text.replace("\\", "")
    text = re.sub(r"\{([^{}]*)\}", r"\1", text)
    return text.strip()


def paragraph(text: str, style: str | None = None, *, centered: bool = False) -> ET.Element:
    p = ET.Element(tag("p"))
    if style or centered:
        ppr = ET.SubElement(p, tag("pPr"))
        if style:
            pstyle = ET.SubElement(ppr, tag("pStyle"))
            pstyle.set(tag("val"), style)
        if centered:
            align = ET.SubElement(ppr, tag("jc"))
            align.set(tag("val"), "center")
    run = ET.SubElement(p, tag("r"))
    t = ET.SubElement(run, tag("t"))
    t.set(f"{{{XML_URI}}}space", "preserve")
    t.text = text
    return p


def author_paragraph(lines: list[str]) -> ET.Element:
    p = ET.Element(tag("p"))
    ppr = ET.SubElement(p, tag("pPr"))
    pstyle = ET.SubElement(ppr, tag("pStyle"))
    pstyle.set(tag("val"), "Author")
    for index, line in enumerate(lines):
        run = ET.SubElement(p, tag("r"))
        if index:
            ET.SubElement(run, tag("br"))
        text = ET.SubElement(run, tag("t"))
        text.set(f"{{{XML_URI}}}space", "preserve")
        text.text = line
    return p


def section_break(first_section: ET.Element) -> ET.Element:
    section = copy.deepcopy(first_section)
    section_type = section.find("w:type", NS)
    if section_type is None:
        section_type = ET.Element(tag("type"))
        section.insert(0, section_type)
    section_type.set(tag("val"), "continuous")
    columns = section.find("w:cols", NS)
    if columns is None:
        columns = ET.SubElement(section, tag("cols"))
    columns.attrib.pop(tag("num"), None)
    columns.set(tag("space"), "36pt")
    p = ET.Element(tag("p"))
    ppr = ET.SubElement(p, tag("pPr"))
    ppr.append(section)
    return p


def add_section_properties(p: ET.Element, section: ET.Element) -> None:
    ppr = p.find("w:pPr", NS)
    if ppr is None:
        ppr = ET.Element(tag("pPr"))
        p.insert(0, ppr)
    old = ppr.find("w:sectPr", NS)
    if old is not None:
        ppr.remove(old)
    section_copy = copy.deepcopy(section)
    section_type = section_copy.find("w:type", NS)
    if section_type is None:
        section_type = ET.Element(tag("type"))
        section_copy.insert(0, section_type)
    section_type.set(tag("val"), "continuous")
    ppr.append(section_copy)


def image_paragraph(rel_id: str) -> ET.Element:
    # 6.65 inches spans the two-column text area of the supplied A4 template.
    width = 6_080_760
    height = round(width * 1180 / 2300)
    p = ET.Element(tag("p"))
    ppr = ET.SubElement(p, tag("pPr"))
    align = ET.SubElement(ppr, tag("jc"))
    align.set(tag("val"), "center")
    run = ET.SubElement(p, tag("r"))
    drawing = ET.SubElement(run, tag("drawing"))
    inline = ET.SubElement(drawing, f"{{{WP_URI}}}inline")
    for side in ("distT", "distB", "distL", "distR"):
        inline.set(side, "0")
    extent = ET.SubElement(inline, f"{{{WP_URI}}}extent")
    extent.set("cx", str(width))
    extent.set("cy", str(height))
    doc_pr = ET.SubElement(inline, f"{{{WP_URI}}}docPr")
    doc_pr.set("id", "1")
    doc_pr.set("name", "System architecture")
    doc_pr.set("descr", "PDF extraction, preprocessing, parallel TF-IDF and TextRank summarization, and optional ROUGE evaluation")
    frame = ET.SubElement(inline, f"{{{WP_URI}}}cNvGraphicFramePr")
    locks = ET.SubElement(frame, f"{{{A_URI}}}graphicFrameLocks")
    locks.set("noChangeAspect", "1")
    graphic = ET.SubElement(inline, f"{{{A_URI}}}graphic")
    graphic_data = ET.SubElement(graphic, f"{{{A_URI}}}graphicData")
    graphic_data.set("uri", PIC_URI)
    pic = ET.SubElement(graphic_data, f"{{{PIC_URI}}}pic")
    nonvisual = ET.SubElement(pic, f"{{{PIC_URI}}}nvPicPr")
    c_nv_pr = ET.SubElement(nonvisual, f"{{{PIC_URI}}}cNvPr")
    c_nv_pr.set("id", "0")
    c_nv_pr.set("name", "system_architecture.png")
    ET.SubElement(nonvisual, f"{{{PIC_URI}}}cNvPicPr")
    fill = ET.SubElement(pic, f"{{{PIC_URI}}}blipFill")
    blip = ET.SubElement(fill, f"{{{A_URI}}}blip")
    blip.set(f"{{{OFFICE_REL_URI}}}embed", rel_id)
    stretch = ET.SubElement(fill, f"{{{A_URI}}}stretch")
    ET.SubElement(stretch, f"{{{A_URI}}}fillRect")
    shape = ET.SubElement(pic, f"{{{PIC_URI}}}spPr")
    transform = ET.SubElement(shape, f"{{{A_URI}}}xfrm")
    off = ET.SubElement(transform, f"{{{A_URI}}}off")
    off.set("x", "0")
    off.set("y", "0")
    ext = ET.SubElement(transform, f"{{{A_URI}}}ext")
    ext.set("cx", str(width))
    ext.set("cy", str(height))
    geometry = ET.SubElement(shape, f"{{{A_URI}}}prstGeom")
    geometry.set("prst", "rect")
    ET.SubElement(geometry, f"{{{A_URI}}}avLst")
    return p


def set_two_columns(section: ET.Element) -> None:
    columns = section.find("w:cols", NS)
    if columns is None:
        columns = ET.SubElement(section, tag("cols"))
    columns.set(tag("num"), "2")
    columns.set(tag("space"), "18pt")


def add_table(rows: list[list[str]]) -> ET.Element:
    table = ET.Element(tag("tbl"))
    props = ET.SubElement(table, tag("tblPr"))
    width = ET.SubElement(props, tag("tblW"))
    width.set(tag("w"), "5000")
    width.set(tag("type"), "pct")
    layout = ET.SubElement(props, tag("tblLayout"))
    layout.set(tag("type"), "fixed")
    borders = ET.SubElement(props, tag("tblBorders"))
    for side, value in (("top", "single"), ("bottom", "single"),
                        ("insideH", "single"), ("left", "nil"),
                        ("right", "nil"), ("insideV", "nil")):
        border = ET.SubElement(borders, tag(side))
        border.set(tag("val"), value)
        if value == "single":
            border.set(tag("sz"), "4")
            border.set(tag("color"), "000000")
    grid = ET.SubElement(table, tag("tblGrid"))
    col_count = len(rows[0])
    total_width = 4800  # fits within the template's two-column text measure
    widths = [int(total_width / col_count)] * col_count
    widths[-1] += total_width - sum(widths)
    for col_width in widths:
        col = ET.SubElement(grid, tag("gridCol"))
        col.set(tag("w"), str(col_width))
    for row_index, values in enumerate(rows):
        row = ET.SubElement(table, tag("tr"))
        if row_index == 0:
            row_props = ET.SubElement(row, tag("trPr"))
            ET.SubElement(row_props, tag("tblHeader"))
        for column_index, value in enumerate(values):
            cell = ET.SubElement(row, tag("tc"))
            cell_props = ET.SubElement(cell, tag("tcPr"))
            cell_width = ET.SubElement(cell_props, tag("tcW"))
            cell_width.set(tag("w"), str(widths[column_index]))
            cell_width.set(tag("type"), "dxa")
            p = ET.SubElement(cell, tag("p"))
            ppr = ET.SubElement(p, tag("pPr"))
            pstyle = ET.SubElement(ppr, tag("pStyle"))
            pstyle.set(tag("val"), "tablecolhead" if row_index == 0 else "tablecopy")
            run = ET.SubElement(p, tag("r"))
            if row_index == 0:
                rpr = ET.SubElement(run, tag("rPr"))
                ET.SubElement(rpr, tag("b"))
            t = ET.SubElement(run, tag("t"))
            t.set(f"{{{XML_URI}}}space", "preserve")
            t.text = clean_inline(value)
            ET.SubElement(cell, tag("p"))
    return table


def parse_markdown(markdown: str, image_rel_id: str) -> list[ET.Element]:
    lines = markdown.splitlines()
    output: list[ET.Element] = []
    i = 0
    title_seen = False
    author_seen = False
    awaiting_figure_caption = False
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("# ") and not title_seen:
            output.append(paragraph(clean_inline(line[2:]), "papertitle"))
            title_seen = True
            i += 1
            continue
        if line.startswith("**[INSERT AUTHOR NAME]**") and not author_seen:
            author_lines = [clean_inline(line.strip(" *"))]
            i += 1
            while i < len(lines) and lines[i].strip() and not lines[i].startswith("## "):
                author_lines.append(clean_inline(lines[i].strip()))
                i += 1
            output.append(author_paragraph(author_lines))
            output.append(section_break(FIRST_SECTION))
            author_seen = True
            continue
        if line.startswith("## "):
            heading = clean_inline(line[3:])
            if heading == "Abstract":
                i += 1
                while i < len(lines) and not lines[i].strip():
                    i += 1
                abstract_lines = []
                while i < len(lines) and lines[i].strip() and not lines[i].startswith("**Index Terms"):
                    abstract_lines.append(clean_inline(lines[i]))
                    i += 1
                p = ET.Element(tag("p"))
                ppr = ET.SubElement(p, tag("pPr"))
                pstyle = ET.SubElement(ppr, tag("pStyle"))
                pstyle.set(tag("val"), "Abstract")
                label_run = ET.SubElement(p, tag("r"))
                label = ET.SubElement(label_run, tag("t"))
                label.text = "Abstract— "
                abstract_run = ET.SubElement(p, tag("r"))
                rpr = ET.SubElement(abstract_run, tag("rPr"))
                bold = ET.SubElement(rpr, tag("b"))
                bold.set(tag("val"), "0")
                size = ET.SubElement(rpr, tag("sz"))
                size.set(tag("val"), "18")
                body_text = ET.SubElement(abstract_run, tag("t"))
                body_text.set(f"{{{XML_URI}}}space", "preserve")
                body_text.text = " ".join(abstract_lines)
                output.append(p)
                continue
            if heading == "References":
                output.append(paragraph("References", "Heading5"))
                i += 1
                while i < len(lines) and not lines[i].startswith("## "):
                    if lines[i].strip():
                        citation = re.sub(r"^\[\d+\]\s*", "", clean_inline(lines[i]))
                        p = paragraph(citation, "references")
                        ppr = p.find("w:pPr", NS)
                        numpr = ET.SubElement(ppr, tag("numPr"))
                        num_id = ET.SubElement(numpr, tag("numId"))
                        num_id.set(tag("val"), "8")
                        output.append(p)
                    i += 1
                continue
            heading_text = re.sub(r"^[IVX]+\.\s*", "", heading)
            output.append(paragraph(heading_text, "Heading1"))
            i += 1
            continue
        if line.startswith("**Index Terms"):
            terms = clean_inline(line).replace("Index Terms—", "", 1).strip()
            output.append(paragraph("Index Terms— " + terms, "Keywords"))
            i += 1
            continue
        if line.startswith("### "):
            heading = re.sub(r"^[A-Z]\.\s*", "", clean_inline(line[4:]))
            output.append(paragraph(heading, "Heading2"))
            i += 1
            continue
        if line.startswith("**TABLE I."):
            output.append(paragraph(clean_inline(line.replace("**", "")).replace("TABLE I. ", ""), "tablehead"))
            i += 1
            continue
        if line.startswith("![Figure 1."):
            if not output:
                raise RuntimeError("The system architecture figure needs preceding paper text")
            add_section_properties(output[-1], TWO_COLUMN_SECTION)
            output.append(image_paragraph(image_rel_id))
            awaiting_figure_caption = True
            i += 1
            continue
        if line.startswith("|") and i + 1 < len(lines) and lines[i + 1].lstrip().startswith("|---"):
            table_rows: list[list[str]] = []
            while i < len(lines) and lines[i].startswith("|"):
                if not re.fullmatch(r"\|[\s:|\-]+\|", lines[i].strip()):
                    table_rows.append([cell.strip() for cell in lines[i].strip().strip("|").split("|")])
                i += 1
            if table_rows:
                output.append(add_table(table_rows))
            continue
        if line.startswith("**Fig. 1.**"):
            caption = paragraph(clean_inline(line), "figurecaption")
            if awaiting_figure_caption:
                add_section_properties(caption, ONE_COLUMN_SECTION)
                awaiting_figure_caption = False
            output.append(caption)
            i += 1
            continue
        if line.startswith("- "):
            output.append(paragraph(clean_inline(line[2:]), "bulletlist"))
            i += 1
            continue
        if line.startswith("```text"):
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            for code_line in code_lines:
                p = paragraph(code_line, "BodyText")
                rpr = ET.SubElement(p.find("w:r", NS), tag("rPr"))
                fonts = ET.SubElement(rpr, tag("rFonts"))
                fonts.set(tag("ascii"), "Courier New")
                fonts.set(tag("hAnsi"), "Courier New")
                size = ET.SubElement(rpr, tag("sz"))
                size.set(tag("val"), "12")
                output.append(p)
            continue
        if line.startswith("\\[") or line.startswith("\\]"):
            i += 1
            continue
        output.append(paragraph(clean_inline(line), "BodyText"))
        i += 1
    return output


def main() -> None:
    with zipfile.ZipFile(TEMPLATE) as source:
        files = {name: source.read(name) for name in source.namelist()}
    document = ET.fromstring(files["word/document.xml"])
    document.attrib.pop("{http://schemas.openxmlformats.org/markup-compatibility/2006}Ignorable", None)
    body = document.find("w:body", NS)
    if body is None:
        raise RuntimeError("Template document has no WordprocessingML body")
    section_nodes = body.findall(".//w:sectPr", NS)
    if len(section_nodes) < 2:
        raise RuntimeError("Template does not contain the expected title and body sections")
    global FIRST_SECTION
    FIRST_SECTION = section_nodes[0]
    final_section = copy.deepcopy(section_nodes[-1])
    set_two_columns(final_section)
    global TWO_COLUMN_SECTION, ONE_COLUMN_SECTION
    TWO_COLUMN_SECTION = copy.deepcopy(final_section)
    ONE_COLUMN_SECTION = copy.deepcopy(final_section)
    columns = ONE_COLUMN_SECTION.find("w:cols", NS)
    if columns is not None:
        columns.attrib.pop(tag("num"), None)
    for child in list(body):
        body.remove(child)
    relations = ET.fromstring(files["word/_rels/document.xml.rels"])
    relation_ids = [int(rel.get("Id", "rId0")[3:]) for rel in relations if rel.get("Id", "").startswith("rId") and rel.get("Id", "")[3:].isdigit()]
    image_rel_id = f"rId{max(relation_ids, default=0) + 1}"
    relationship = ET.SubElement(relations, f"{{{REL_URI}}}Relationship")
    relationship.set("Id", image_rel_id)
    relationship.set("Type", f"{OFFICE_REL_URI}/image")
    relationship.set("Target", "media/system_architecture.png")
    files["word/_rels/document.xml.rels"] = ET.tostring(relations, encoding="utf-8", xml_declaration=True)

    content_types = ET.fromstring(files["[Content_Types].xml"])
    if not any(node.get("Extension") == "png" for node in content_types):
        png_type = ET.SubElement(content_types, f"{{{CT_URI}}}Default")
        png_type.set("Extension", "png")
        png_type.set("ContentType", "image/png")
    files["[Content_Types].xml"] = ET.tostring(content_types, encoding="utf-8", xml_declaration=True)

    for child in parse_markdown(MARKDOWN.read_text(encoding="utf-8"), image_rel_id):
        body.append(child)
    body.append(final_section)
    files["word/document.xml"] = ET.tostring(document, encoding="utf-8", xml_declaration=True)
    files[MEDIA_PART] = FIGURE.read_bytes()

    core = ET.fromstring(files["docProps/core.xml"])
    title = core.find(f"{{{DC_URI}}}title")
    if title is not None:
        title.text = "A Modular Extractive Summarization System for Research Papers Using TF-IDF and TextRank"
    files["docProps/core.xml"] = ET.tostring(core, encoding="utf-8", xml_declaration=True)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED) as target:
        for name, content in files.items():
            target.writestr(name, content)
    print(f"Created {OUTPUT}")


FIRST_SECTION: ET.Element
TWO_COLUMN_SECTION: ET.Element
ONE_COLUMN_SECTION: ET.Element

if __name__ == "__main__":
    main()
