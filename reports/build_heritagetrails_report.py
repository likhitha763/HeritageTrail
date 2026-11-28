from pathlib import Path
import shutil
import tempfile

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports" / "HeritageTrails_DBMS_Mini_Project_Report.docx"
INK = "252A23"
GREEN = "355542"
GOLD = "D3A764"
ORANGE = "D87532"
PALE = "F4F1E9"
MUTED = "73786F"
WHITE = "FFFFFF"


def shade(cell, fill):
    properties = cell._tc.get_or_add_tcPr()
    element = OxmlElement("w:shd")
    element.set(qn("w:fill"), fill)
    properties.append(element)


def set_cell_margins(cell, top=90, start=100, bottom=90, end=100):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    margins = tc_pr.first_child_found_in("w:tcMar")
    if margins is None:
        margins = OxmlElement("w:tcMar")
        tc_pr.append(margins)
    for side, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = margins.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            margins.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def prevent_row_split(row):
    properties = row._tr.get_or_add_trPr()
    properties.append(OxmlElement("w:cantSplit"))


def set_repeat_table_header(row):
    properties = row._tr.get_or_add_trPr()
    properties.append(OxmlElement("w:tblHeader"))


def set_cell_text(cell, text, bold=False, color=INK, size=9.5):
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.05
    run = paragraph.add_run(str(text))
    run.bold = bold
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    set_cell_margins(cell)


def set_table_borders(table, color="D8D6CD", size="5"):
    properties = table._tbl.tblPr
    borders = properties.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        properties.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = "w:" + edge
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), size)
        element.set(qn("w:color"), color)


def add_page_field(paragraph, code):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = code
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for item in (begin, instruction, separate, placeholder, end):
        run._r.append(item)


def set_repeat_fields(document):
    settings = document.settings._element
    update_fields = OxmlElement("w:updateFields")
    update_fields.set(qn("w:val"), "true")
    settings.append(update_fields)


def set_table_widths(table, widths):
    for row in table.rows:
        for index, width in enumerate(widths):
            row.cells[index].width = Inches(width)


def add_table(document, headers, rows, widths=None, font_size=9.2):
    table = document.add_table(rows=1, cols=len(headers))
    table.autofit = False
    set_table_borders(table)
    for index, header in enumerate(headers):
        shade(table.rows[0].cells[index], GREEN)
        set_cell_text(table.rows[0].cells[index], header, bold=True, color=WHITE, size=font_size)
    set_repeat_table_header(table.rows[0])
    prevent_row_split(table.rows[0])
    for row_data in rows:
        cells = table.add_row().cells
        prevent_row_split(table.rows[-1])
        for index, value in enumerate(row_data):
            if len(table.rows) % 2 == 0:
                shade(cells[index], "F7F6F1")
            set_cell_text(cells[index], value, size=font_size)
    if widths:
        set_table_widths(table, widths)
    document.add_paragraph().paragraph_format.space_after = Pt(1)
    return table


def add_body(document, text, italic=False, bold_lead=None):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.paragraph_format.first_line_indent = Inches(0.28)
    paragraph.paragraph_format.line_spacing = 1.35
    paragraph.paragraph_format.space_after = Pt(6)
    if bold_lead and text.startswith(bold_lead):
        run = paragraph.add_run(bold_lead)
        run.bold = True
        paragraph.add_run(text[len(bold_lead):])
    else:
        run = paragraph.add_run(text)
        run.italic = italic
    return paragraph


def add_bullet(document, text, numbered=False):
    style = "List Number" if numbered else "List Bullet"
    paragraph = document.add_paragraph(style=style)
    paragraph.paragraph_format.left_indent = Inches(0.32)
    paragraph.paragraph_format.first_line_indent = Inches(-0.15)
    paragraph.paragraph_format.line_spacing = 1.18
    paragraph.paragraph_format.space_after = Pt(3)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.add_run(text)
    return paragraph


def add_heading(document, text, level=2):
    paragraph = document.add_heading(text, level=level)
    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    paragraph.paragraph_format.space_after = Pt(5)
    return paragraph


def add_chapter(document, number, title):
    document.add_page_break()
    heading = document.add_heading(f"CHAPTER {number}: {title.upper()}", level=1)
    heading.paragraph_format.page_break_before = False
    heading.paragraph_format.space_before = Pt(0)
    heading.paragraph_format.space_after = Pt(12)
    return heading


def add_caption(document, text):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(3)
    paragraph.paragraph_format.space_after = Pt(9)
    run = paragraph.add_run(text)
    run.italic = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor.from_string(MUTED)


def insert_toc_field(paragraph):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = ' TOC \\o "1-2" \\h \\z \\u '
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    fallback = OxmlElement("w:t")
    fallback.text = "Open this document in Microsoft Word and update the table to display page numbers."
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for item in (begin, instruction, separate, fallback, end):
        run._r.append(item)


def make_diagrams(folder):
    regular = r"C:\Windows\Fonts\times.ttf"
    bold = r"C:\Windows\Fonts\timesbd.ttf"
    font = lambda size, is_bold=False: ImageFont.truetype(bold if is_bold else regular, size)

    def rounded(draw, box, fill, outline=GREEN, radius=18, width=3):
        draw.rounded_rectangle(box, radius=radius, fill="#" + fill, outline="#" + outline, width=width)

    def arrow(draw, start, end, color=ORANGE, width=5):
        draw.line((start, end), fill="#" + color, width=width)
        import math
        angle = math.atan2(end[1] - start[1], end[0] - start[0])
        size = 17
        points = [
            end,
            (end[0] - size * math.cos(angle - 0.48), end[1] - size * math.sin(angle - 0.48)),
            (end[0] - size * math.cos(angle + 0.48), end[1] - size * math.sin(angle + 0.48)),
        ]
        draw.polygon(points, fill="#" + color)

    architecture = Image.new("RGB", (2000, 900), "white")
    draw = ImageDraw.Draw(architecture)
    draw.text((1000, 55), "HERITAGETRAILS APPLICATION ARCHITECTURE", fill="#" + INK, font=font(42, True), anchor="mm")
    boxes = [
        (100, 230, 610, 610, "WEB CLIENT / REACT", ["Home · Explore tours", "Ordered route timeline", "Booking form · My bookings", "Travel guide"]),
        (745, 230, 1255, 610, "REST API / EXPRESS", ["GET itinerary catalog", "GET ordered itinerary stops", "POST booking · PATCH payment", "Validation · price calculation"]),
        (1390, 230, 1900, 610, "MYSQL DATABASE", ["7 relational tables", "Stored procedure", "Capacity + duplicate triggers", "Foreign keys · soft-delete flags"]),
    ]
    for x1, y1, x2, y2, title, lines in boxes:
        rounded(draw, (x1, y1, x2, y2), PALE, GREEN)
        draw.text(((x1 + x2) // 2, y1 + 48), title, fill="#" + GREEN, font=font(30, True), anchor="mm")
        for index, line in enumerate(lines):
            draw.text(((x1 + x2) // 2, y1 + 125 + index * 54), line, fill="#" + INK, font=font(24), anchor="mm")
    arrow(draw, (620, 420), (735, 420))
    arrow(draw, (1265, 420), (1380, 420))
    draw.text((680, 350), "HTTP / JSON", fill="#" + MUTED, font=font(20), anchor="mm")
    draw.text((1320, 350), "mysql2 / SQL", fill="#" + MUTED, font=font(20), anchor="mm")
    architecture_path = folder / "architecture.png"
    architecture.save(architecture_path)

    erd = Image.new("RGB", (2200, 1460), "white")
    draw = ImageDraw.Draw(erd)
    draw.text((1100, 55), "HERITAGETRAILS RELATIONAL ENTITY–RELATIONSHIP MODEL", fill="#" + INK, font=font(40, True), anchor="mm")
    entities = {
        "Cities": (90, 160, ["PK CityID", "Name", "State", "HistoricalSignificance", "IsActive"]),
        "Landmarks": (670, 160, ["PK LandmarkID", "FK CityID", "Name", "Description", "EntryFee · IsActive"]),
        "Itineraries": (90, 640, ["PK ItineraryID", "Title", "BasePrice", "DurationHours", "IsActive"]),
        "Itinerary_Stops": (670, 640, ["PK StopID", "FK ItineraryID", "FK LandmarkID", "StopOrder", "IsActive"]),
        "TourModes": (1470, 160, ["PK TourModeID", "ModeCode · ModeName", "CapacityUnit", "Description", "IsActive"]),
        "Itinerary_Modes": (1470, 640, ["PK/FK ItineraryID", "PK/FK TourModeID", "CapacityLimit", "IsActive"]),
        "Bookings": (930, 1080, ["PK BookingID", "FK ItineraryID + TourModeID", "Customer · TravelDate", "GroupSize · VehicleCount", "FinalPrice · PaymentStatus"]),
    }
    box_width, box_height = 445, 300
    locations = {}
    for name, (x, y, fields) in entities.items():
        locations[name] = (x, y, x + box_width, y + box_height)
        draw.rounded_rectangle(locations[name], radius=16, fill="#F7F6F1", outline="#" + GREEN, width=4)
        draw.rounded_rectangle((x, y, x + box_width, y + 58), radius=16, fill="#" + GREEN)
        draw.rectangle((x, y + 36, x + box_width, y + 58), fill="#" + GREEN)
        draw.text((x + box_width // 2, y + 30), name, fill="white", font=font(26, True), anchor="mm")
        for index, field in enumerate(fields):
            draw.text((x + 24, y + 88 + index * 39), field, fill="#" + INK, font=font(20))

    def connect(start, end, label):
        arrow(draw, start, end, width=4)
        midpoint = ((start[0] + end[0]) // 2, (start[1] + end[1]) // 2 - 22)
        draw.text(midpoint, label, fill="#" + ORANGE, font=font(19, True), anchor="mm")

    connect((535, 260), (660, 260), "1 : many")
    connect((535, 795), (660, 795), "1 : many")
    connect((915, 465), (915, 630), "1 : many")
    connect((530, 820), (660, 820), "1 : many")
    connect((1345, 795), (1460, 795), "bridge")
    connect((535, 840), (1460, 860), "1 : many")
    connect((1695, 465), (1695, 630), "1 : many")
    connect((1690, 945), (1350, 1120), "composite FK")
    connect((1300, 945), (1190, 1080), "route + mode")
    erd_path = folder / "erd.png"
    erd.save(erd_path)

    flow = Image.new("RGB", (1800, 1050), "white")
    draw = ImageDraw.Draw(flow)
    draw.text((900, 55), "BOOKING AND DATABASE VALIDATION FLOW", fill="#" + INK, font=font(42, True), anchor="mm")
    steps = [
        ("1", "Visitor selects", "route, mode, date, party"),
        ("2", "API validates", "input and mode capacity"),
        ("3", "API calculates", "base + active stop fees"),
        ("4", "MySQL trigger", "checks dated capacity"),
        ("5", "Booking stored", "locked total · Pending"),
    ]
    left = 60
    for index, (number, title, detail) in enumerate(steps):
        x = left + index * 350
        box = (x, 280, x + 300, 610)
        rounded(draw, box, PALE, GREEN)
        draw.ellipse((x + 112, 220, x + 188, 296), fill="#" + ORANGE)
        draw.text((x + 150, 258), number, fill="white", font=font(36, True), anchor="mm")
        draw.text((x + 150, 385), title, fill="#" + GREEN, font=font(27, True), anchor="mm")
        draw.text((x + 150, 450), detail, fill="#" + INK, font=font(20), anchor="mm")
        if index < len(steps) - 1:
            arrow(draw, (x + 305, 445), (x + 340, 445), width=4)
    draw.text((900, 760), "Capacity unit: PEOPLE for walking / bus; VEHICLES for self-drive", fill="#" + MUTED, font=font(26), anchor="mm")
    flow_path = folder / "booking_flow.png"
    flow.save(flow_path)
    return architecture_path, erd_path, flow_path


def add_picture(document, image_path, width=6.35):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(1)
    paragraph.add_run().add_picture(str(image_path), width=Inches(width))


def configure_document(document):
    section = document.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(0.82)
    section.bottom_margin = Inches(0.78)
    section.left_margin = Inches(1.05)
    section.right_margin = Inches(0.88)
    section.header_distance = Inches(0.35)
    section.footer_distance = Inches(0.38)
    section.different_first_page_header_footer = True
    styles = document.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor.from_string(INK)
    normal.paragraph_format.line_spacing = 1.35
    normal.paragraph_format.space_after = Pt(6)
    for name, size, color in (("Heading 1", 16, INK), ("Heading 2", 13, GREEN), ("Heading 3", 11.5, INK)):
        style = styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.keep_with_next = True
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = header.add_run("HERITAGETRAILS  |  DBMS MINI-PROJECT")
    run.font.name = "Times New Roman"
    run.font.size = Pt(8)
    run.font.color.rgb = RGBColor.from_string(MUTED)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("SAHYADRI COLLEGE OF ENGINEERING & MANAGEMENT  •  ")
    run.font.name = "Times New Roman"
    run.font.size = Pt(8)
    run.font.color.rgb = RGBColor.from_string(MUTED)
    add_page_field(footer, "PAGE")
    set_repeat_fields(document)


def add_cover(document):
    table = document.add_table(rows=1, cols=2)
    table.autofit = False
    set_table_widths(table, [0.23, 5.85])
    shade(table.cell(0, 0), ORANGE)
    shade(table.cell(0, 1), "FFFFFF")
    table.cell(0, 0).text = ""
    table.cell(0, 0).width = Inches(0.23)
    table.cell(0, 1).width = Inches(5.85)
    table.cell(0, 0).vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    set_cell_margins(table.cell(0, 0), 0, 0, 0, 0)
    set_cell_margins(table.cell(0, 1), 420, 420, 420, 420)
    cell = table.cell(0, 1)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    r = p.add_run("SAHYADRI COLLEGE OF ENGINEERING & MANAGEMENT")
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(17)
    r.font.color.rgb = RGBColor.from_string(INK)
    p = cell.add_paragraph("ADYAR, MANGALURU")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    p.runs[0].font.name = "Times New Roman"
    p.runs[0].font.size = Pt(12)
    p = cell.add_paragraph("DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(35)
    p.runs[0].bold = True
    p.runs[0].font.name = "Times New Roman"
    p.runs[0].font.size = Pt(13)
    p = cell.add_paragraph("DBMS MINI-PROJECT REPORT")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(22)
    p.runs[0].bold = True
    p.runs[0].font.name = "Times New Roman"
    p.runs[0].font.size = Pt(15)
    p.runs[0].font.color.rgb = RGBColor.from_string(ORANGE)
    p = cell.add_paragraph("HERITAGETRAILS")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    p.runs[0].bold = True
    p.runs[0].font.name = "Times New Roman"
    p.runs[0].font.size = Pt(28)
    p.runs[0].font.color.rgb = RGBColor.from_string(GREEN)
    p = cell.add_paragraph("A MULTI-CITY HERITAGE TOUR PLANNER")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(24)
    p.runs[0].italic = True
    p.runs[0].font.name = "Times New Roman"
    p.runs[0].font.size = Pt(15)
    p = cell.add_paragraph("Submitted in partial fulfilment of the requirements for the\nDBMS Mini-Project, Fifth Semester")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(28)
    for run in p.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
    p = cell.add_paragraph("Submitted by")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].bold = True
    p.runs[0].font.name = "Times New Roman"
    p.runs[0].font.size = Pt(12)
    p = cell.add_paragraph("Likhitha  |  4SF24CS093\nKeerthana Girish  |  4SF24CS081")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(22)
    for run in p.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(13)
    p = cell.add_paragraph("Project Guide: ______________________________")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(25)
    p.runs[0].font.name = "Times New Roman"
    p.runs[0].font.size = Pt(11)
    p = cell.add_paragraph("ACADEMIC YEAR 2026–27")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].bold = True
    p.runs[0].font.name = "Times New Roman"
    p.runs[0].font.size = Pt(12)
    document.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def build_report():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    document = Document()
    configure_document(document)
    diagram_folder = Path(tempfile.mkdtemp(prefix="heritagetrails-report-"))
    architecture, erd, flow = make_diagrams(diagram_folder)
    add_cover(document)

    add_heading(document, "CERTIFICATE", 1)
    add_body(document, "This is to certify that the mini-project report entitled “HERITAGETRAILS: A MULTI-CITY HERITAGE TOUR PLANNER” is a bonafide record of the work carried out by Likhitha (4SF24CS093) and Keerthana Girish (4SF24CS081), students of the Department of Computer Science & Engineering, Sahyadri College of Engineering & Management, Mangaluru, during the academic year 2026–27, in partial fulfilment of the requirements of the DBMS Mini-Project in the Fifth Semester.")
    add_body(document, "The project work has been reviewed and is approved for submission. The work described in this report is based on the project source code and database scripts available at the time of preparation.")
    document.add_paragraph("\n\n")
    add_table(document, ["Project Guide", "Head of Department", "External Examiner"], [["Name & signature: __________________", "Name & signature: __________________", "Signature: __________________"]], [2.05, 2.05, 1.98], 9)
    document.add_paragraph("\n")
    add_body(document, "Place: Mangaluru                                      Date: __________________")

    document.add_page_break()
    add_heading(document, "DECLARATION", 1)
    add_body(document, "We hereby declare that the mini-project entitled “HERITAGETRAILS: A MULTI-CITY HERITAGE TOUR PLANNER” is our work carried out as part of the DBMS Mini-Project during the Fifth Semester of the academic year 2026–27 at Sahyadri College of Engineering & Management, Mangaluru.")
    add_body(document, "This report describes the implemented project as represented by its source code, SQL schema, and sample data. External material and locally used images are acknowledged in the references and project documentation. This report has not been submitted elsewhere for an award.")
    document.add_paragraph("\n\n")
    add_table(document, ["Student", "USN", "Signature"], [["Likhitha", "4SF24CS093", "__________________"], ["Keerthana Girish", "4SF24CS081", "__________________"]], [2.2, 1.7, 2.18])
    add_body(document, "Place: Mangaluru                                      Date: __________________")

    document.add_page_break()
    add_heading(document, "ABSTRACT", 1)
    add_body(document, "HeritageTrails is a database-backed web application for discovering and booking curated heritage itineraries across Indian cities. The system models cities, landmarks, ordered itinerary stops, travel modes, route-specific capacities, and visitor bookings in a relational MySQL database. The sample dataset contains 16 cities, 85 landmarks, 26 itineraries, and three travel options: walking, self-drive car, and tourist bus.")
    add_body(document, "A Node.js and Express REST API supplies itinerary data to a React frontend. Visitors can search tours, inspect stop sequences, select an available travel mode, and submit a dated booking. A stored procedure returns active itinerary details in visit order. Database triggers prevent duplicate landmark assignments and enforce capacity using mode-appropriate units: people for walking and bus options, and vehicle slots for self-drive. The booking workflow calculates a total from the route base price and active landmark entry fees and stores that total as the booking price.")
    add_body(document, "The schema uses primary keys, foreign keys, bridge tables, and active-state flags to preserve historical booking records when catalogue data is retired. This report documents the requirements, relational design, application architecture, implementation, and a verification plan. Static checks completed for this report include the backend JavaScript syntax check and production frontend build; live database integration and end-to-end booking tests require a configured MySQL instance and were not claimed as executed.")
    p = document.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    r = p.add_run("Keywords: ")
    r.bold = True
    p.add_run("Relational database, MySQL, heritage tourism, stored procedure, trigger, React, Express, booking capacity.")

    document.add_page_break()
    add_heading(document, "ACKNOWLEDGEMENT", 1)
    add_body(document, "We express our sincere gratitude to the management and faculty of Sahyadri College of Engineering & Management, Mangaluru, and to the Department of Computer Science & Engineering for the academic environment and facilities provided for this mini-project.")
    add_body(document, "We thank our project guide and the faculty members who provided direction and feedback during the design and development of HeritageTrails. We also acknowledge the authors and maintainers of the open-source software used in the project, including MySQL, Node.js, Express, React, and Vite.")
    add_body(document, "Finally, we are grateful to our families and classmates for their encouragement and support.")

    document.add_page_break()
    add_heading(document, "TABLE OF CONTENTS", 1)
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(0)
    insert_toc_field(paragraph)
    document.add_page_break()

    add_chapter(document, 1, "Introduction")
    add_heading(document, "1.1 Background", 2)
    add_body(document, "Heritage tourism brings together historic places, cultural memory, architecture, and living traditions. A visitor planning a multi-stop tour needs more than a list of destinations: the stops must be presented in a meaningful sequence, relevant information should be easy to retrieve, and reservations should respect the capacity of the selected travel option.")
    add_body(document, "HeritageTrails addresses this need through a relational database-backed catalogue of Indian city itineraries. The application separates city and landmark records from route definitions, allowing landmarks to be reused in routes while preserving visit order. It supports walking groups, self-drive visitors who arrange their own cars, and tourist-bus passenger seats.")
    add_heading(document, "1.2 Problem Statement", 2)
    add_body(document, "A simple flat-file catalogue can duplicate landmark descriptions, lose the order of route stops, and provide no central enforcement of booking limits. The project therefore requires a normalized database model that represents routes and stops, supports multiple transport options, protects historical booking data, and rejects bookings that exceed date-specific capacity.")
    add_heading(document, "1.3 Project Objectives", 2)
    for item in [
        "Design a relational database for cities, landmarks, itineraries, travel modes, and bookings.",
        "Represent the ordered sequence of stops with a route-to-landmark bridge table.",
        "Expose catalogue, route details, booking lookup, and booking actions through REST endpoints.",
        "Implement stored-procedure and trigger logic for ordered route retrieval, duplicate prevention, and capacity validation.",
        "Provide a responsive web interface for tour discovery, route review, reservation, and booking retrieval.",
        "Preserve historical records and the final booked price when catalogue records are made inactive.",
    ]:
        add_bullet(document, item)
    add_heading(document, "1.4 Scope and Assumptions", 2)
    add_body(document, "The seed dataset defines 16 cities, 85 landmarks, 26 itineraries, three transport modes, and sample bookings. A visitor chooses one mode for the whole itinerary. Self-drive capacity is measured in cars arranged by visitors; the application does not rent cars, manage a fleet, dispatch vehicles, sell fuel, or coordinate bus operators. The tourist-bus option tracks passenger seats only. An administrator CRUD interface, user authentication, verified email ownership, and production payment processing are outside the implemented scope.")
    add_heading(document, "1.5 Development Method", 2)
    add_body(document, "Development follows a layered approach: specify the use case, create the relational schema and seed data, implement database routines, expose those operations through an Express API, build a React interface, and verify build and database behavior. The report distinguishes source-inspection and build checks from integration tests that require a running database.")

    add_chapter(document, 2, "Requirements Analysis")
    add_heading(document, "2.1 Stakeholders and Users", 2)
    add_table(document, ["Actor", "Goal", "System interaction"], [
        ["Visitor", "Discover a route and reserve places", "Searches tours, reviews ordered stops, submits a booking, and retrieves it by email."],
        ["Catalogue maintainer", "Keep route and landmark information current", "Maintains seed/catalogue data in MySQL; a web-based administration workflow is not implemented."],
        ["Project evaluator", "Assess DBMS design and integration", "Reviews schema, stored procedure, triggers, API behavior, and application build."],
    ], [1.1, 2.05, 2.93])
    add_heading(document, "2.2 Functional Requirements", 2)
    for item in [
        "FR-01: List active routes with base price, duration, destination information, travel modes, and mode capacities.",
        "FR-02: Search/filter catalogue records by destination and related itinerary or landmark text.",
        "FR-03: Retrieve active stops in StopOrder with landmark descriptions, city, and entry fees.",
        "FR-04: Accept a booking with customer name/email, route, travel mode, travel date, group size, and optional self-drive vehicle count.",
        "FR-05: Calculate and persist the group total based on the route base price and active stop entry fees.",
        "FR-06: Reject invalid booking input and capacity overflow; return a clear API error.",
        "FR-07: Look up active reservations by the email address provided at booking.",
        "FR-08: Update payment status through a demonstration endpoint; this is not a payment-gateway integration.",
        "FR-09: Hide inactive routes, stops, landmarks, and cities from active browsing while retaining historical rows.",
    ]:
        add_bullet(document, item)
    add_heading(document, "2.3 Non-Functional Requirements", 2)
    add_table(document, ["Attribute", "Requirement"], [
        ["Integrity", "Use keys and database-side rules to prevent invalid references, duplicate route landmarks, and over-capacity inserts."],
        ["Maintainability", "Separate React presentation, Express API logic, and MySQL persistence."],
        ["Usability", "Present route stops in sequence and disclose the capacity unit for the selected mode."],
        ["Portability", "Use Node.js, React, and MySQL with environment-based database configuration."],
        ["Privacy", "The current demonstration lookup uses email without authentication; production deployment needs identity verification."],
    ], [1.25, 4.83])
    add_heading(document, "2.4 System Feasibility", 2)
    add_body(document, "Technical feasibility is supported by a conventional three-tier stack and the project’s existing source and SQL scripts. The use of open-source runtime and database components keeps the educational prototype inexpensive to operate. Operational feasibility is limited to a local demonstration: MySQL must be installed, schema and seed scripts must be run, and database credentials must be configured outside version control.")

    add_chapter(document, 3, "System Design")
    add_heading(document, "3.1 Architecture", 2)
    add_body(document, "The React single-page application calls the Express API using JSON over HTTP. The API validates request values, executes parameterized SQL with the mysql2 promise driver, and returns JSON results. MySQL stores the catalogue and booking records and enforces selected integrity rules in stored routines and triggers.")
    add_picture(document, architecture, 6.2)
    add_caption(document, "Figure 3.1: Three-tier HeritageTrails application architecture")
    add_heading(document, "3.2 Entity–Relationship Design", 2)
    add_body(document, "Cities have multiple landmarks. Itineraries and landmarks have a many-to-many relationship resolved by Itinerary_Stops, which stores StopOrder. Itineraries and TourModes also have a many-to-many relationship resolved by Itinerary_Modes, which stores the capacity for a mode on that route. Bookings reference the selected route/mode pair through a composite foreign key.")
    add_picture(document, erd, 6.3)
    add_caption(document, "Figure 3.2: Entity–relationship model derived from schema.sql")
    add_heading(document, "3.3 Relational Schema", 2)
    add_table(document, ["Relation", "Primary key", "Important attributes / references"], [
        ["Cities", "CityID", "Name, State, HistoricalSignificance, IsActive"],
        ["Landmarks", "LandmarkID", "CityID → Cities; Name, Description, EntryFee, IsActive"],
        ["Itineraries", "ItineraryID", "Title, BasePrice, DurationHours, IsActive"],
        ["Itinerary_Stops", "StopID", "ItineraryID → Itineraries; LandmarkID → Landmarks; StopOrder"],
        ["TourModes", "TourModeID", "ModeCode, ModeName, CapacityUnit, Description, IsActive"],
        ["Itinerary_Modes", "ItineraryID + TourModeID", "CapacityLimit, IsActive; both columns are foreign keys"],
        ["Bookings", "BookingID", "Composite route/mode FK; TravelDate, GroupSize, VehicleCount, FinalPrice, PaymentStatus"],
    ], [1.45, 1.55, 3.08], 8.8)
    add_heading(document, "3.4 Normalization", 2)
    add_body(document, "First Normal Form (1NF): each table stores atomic attributes and each row is identified by a key. Lists of route stops and available modes are not stored as repeating columns.")
    add_body(document, "Second Normal Form (2NF): non-key attributes in the composite-key Itinerary_Modes relation describe the complete route/mode pairing. The other relations use a single-column primary key.")
    add_body(document, "Third Normal Form (3NF): city details depend on CityID, landmark details depend on LandmarkID, and route details depend on ItineraryID. These facts are stored once in their respective relations rather than being repeated in each booking or route stop. FinalPrice is intentionally stored in Bookings as a historical price snapshot.")
    add_heading(document, "3.5 Integrity Constraints", 2)
    for item in [
        "Primary keys uniquely identify city, landmark, itinerary, stop, mode, and booking rows.",
        "Foreign keys connect landmarks to cities, stops to routes/landmarks, and offered modes to their route and mode records.",
        "Bookings reference a valid Itinerary_Modes pair, preventing booking an unsupported mode for a route.",
        "IsActive flags support soft retirement of catalogue rows without physically deleting dependent history.",
        "Database triggers enforce duplicate-stop and mode-specific dated capacity rules on inserts.",
    ]:
        add_bullet(document, item)
    add_heading(document, "3.6 Data Dictionary: Booking Semantics", 2)
    add_table(document, ["Field", "Meaning", "Rule"], [
        ["TravelDate", "Date of the tour reservation", "Capacity is tallied separately for each itinerary, mode, and date."],
        ["GroupSize", "Number of people in the party", "At least one; used for walking and bus seats."],
        ["VehicleCount", "Cars arranged by self-drive guests", "At least one for vehicle capacity; cannot exceed group size."],
        ["FinalPrice", "Locked total for the booking", "Per-person base price plus eligible stop fees, multiplied by group size."],
        ["PaymentStatus", "Current demo payment status", "Defaults to Pending; demo endpoint can mark a booking Paid."],
        ["IsActive", "Whether a booking appears in active lookup", "Does not physically erase the booking row."],
    ], [1.25, 2.1, 2.73])

    add_chapter(document, 4, "Implementation")
    add_heading(document, "4.1 Technology Stack", 2)
    add_table(document, ["Layer", "Technology", "Implementation role"], [
        ["Database", "MySQL", "Relational storage, stored procedure, foreign keys, triggers, and seed records."],
        ["Backend", "Node.js, Express, mysql2", "REST endpoints, request validation, price calculation, database access."],
        ["Frontend", "React 18, React Router, Vite", "Single-page tour catalog, detail views, booking form, and booking lookup."],
        ["Configuration", "dotenv", "Loads local database settings from environment variables."],
    ], [1.05, 2.0, 3.03])
    add_heading(document, "4.2 Database Procedure and Triggers", 2)
    add_body(document, "GetItineraryDetails accepts an itinerary identifier and joins Itineraries, Itinerary_Stops, Landmarks, and Cities. It filters inactive records and orders the result by StopOrder, supplying the timeline used by the detail page.")
    add_body(document, "PreventDuplicateLandmark runs before an itinerary-stop insert. It counts existing rows for the route and landmark pair and signals a SQL exception if the pair already exists.")
    add_body(document, "CheckCapacityConstraint runs before a booking insert. It rejects a party smaller than one, unavailable route/mode pairs, invalid vehicle counts, and dated usage above CapacityLimit. Walking and bus bookings sum GroupSize; self-drive bookings sum VehicleCount. Capacity is scoped to the same itinerary, mode, and travel date.")
    add_heading(document, "4.3 REST API", 2)
    add_table(document, ["Method and endpoint", "Purpose", "Key behavior"], [
        ["GET /api/itineraries", "Catalogue", "Returns active routes and available modes; adds city and landmark-derived search text."],
        ["GET /api/itineraries/:id", "Route detail", "Calls GetItineraryDetails and returns ordered stops."],
        ["POST /api/bookings", "Create reservation", "Validates fields, prices the group, inserts a booking, returns confirmation."],
        ["GET /api/bookings?email=…", "Booking lookup", "Returns active reservations for a syntactically valid email."],
        ["PATCH /api/bookings/:id/payment", "Demo status update", "Marks a matching booking Paid; does not process a real payment."],
    ], [2.0, 1.25, 2.83], 8.9)
    add_heading(document, "4.4 Booking Price Calculation", 2)
    add_body(document, "The API queries the active itinerary and selected mode, then adds the entry fees for active stops, landmarks, and cities. The resulting per-person amount is multiplied by GroupSize and stored in FinalPrice. Recording the final total at insertion protects the booking from later changes to base prices or landmark fees.")
    add_body(document, "Illustrative example: if a route base price is ₹500 and eligible active stop fees total ₹50, a party of three is charged a recorded total of (₹500 + ₹50) × 3 = ₹1,650. This example explains the implemented formula; it is not a live quote.")
    add_heading(document, "4.5 Frontend Pages and User Flow", 2)
    add_table(document, ["Page", "User-facing capability"], [
        ["Home", "Introduces the service and highlights destinations/routes."],
        ["Explore Tours", "Displays routes and supports discovery/search."],
        ["Tour detail", "Shows city context, ordered landmark timeline, available modes, capacity, and booking form."],
        ["My Bookings", "Finds reservations by email and presents a digital pass; demo payment controls are clearly non-production."],
        ["Travel Guide", "Provides visitor information and image attribution."],
    ], [1.45, 4.63])
    add_picture(document, flow, 6.1)
    add_caption(document, "Figure 4.1: Booking request and database validation sequence")
    add_heading(document, "4.6 Deployment Configuration", 2)
    add_body(document, "The local setup uses schema.sql followed by seed.sql against a new MySQL database. The API reads DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME, CLIENT_ORIGIN, and PORT from the local environment. The frontend is served by Vite during development, which proxies API requests to the backend. Secret values in .env must remain private and must not be committed.")

    add_chapter(document, 5, "Testing and Results")
    add_heading(document, "5.1 Verification Approach", 2)
    add_body(document, "Verification is separated into source/build checks and database-dependent integration scenarios. At report preparation, `npm run check` completed successfully for the Node.js API, and `npm --prefix frontend run build` completed successfully for the React application. No live MySQL integration test is claimed because it requires a locally configured database, schema, and seed dataset.")
    add_heading(document, "5.2 Functional Test Cases", 2)
    add_table(document, ["ID", "Scenario", "Expected outcome / verification"], [
        ["TC-01", "Run schema.sql on an empty database", "Seven tables, three travel modes, one procedure, and two triggers are created."],
        ["TC-02", "Run seed.sql and count records", "16 cities, 85 landmarks, and 26 itineraries are present."],
        ["TC-03", "Call GetItineraryDetails for route 1", "Returns active route stops in increasing StopOrder."],
        ["TC-04", "Insert an existing route/landmark pair", "PreventDuplicateLandmark signals an error."],
        ["TC-05", "Book valid walking group within limit", "Booking is inserted with group total and Pending status."],
        ["TC-06", "Book group above walking/bus capacity", "Request is rejected; no booking is inserted."],
        ["TC-07", "Book self-drive with invalid car count", "Request/trigger rejects zero cars or cars greater than group size."],
        ["TC-08", "Exceed self-drive vehicle slots", "Trigger rejects the insert for that route, mode, and date."],
        ["TC-09", "Submit malformed email/date/IDs", "API returns a client error with a validation message."],
        ["TC-10", "Retire a landmark using IsActive", "Active route response omits it; historical booking rows remain."],
        ["TC-11", "Query bookings with a valid email", "Matching active bookings are returned; invalid email is rejected."],
        ["TC-12", "Use payment demo action", "Booking status changes to Paid; no real charge is made."],
    ], [0.55, 2.2, 3.33], 8.1)
    add_heading(document, "5.3 Build Results", 2)
    add_table(document, ["Check", "Result", "Evidence"], [
        ["Backend syntax", "PASS", "`npm run check` / Node.js syntax validation completed with exit code 0."],
        ["Frontend production build", "PASS", "`npm --prefix frontend run build` completed; Vite transformed 56 modules."],
        ["Database integration", "NOT RUN", "Requires configured MySQL; scenarios above define the manual verification plan."],
        ["Browser end-to-end booking", "NOT RUN", "Requires API + MySQL + seed data and a running browser session."],
    ], [1.6, 1.05, 3.43])
    add_heading(document, "5.4 Observations", 2)
    add_body(document, "The implementation places key capacity checks in MySQL as well as validating request fields in the API. This gives both the browser workflow and direct database inserts a rule boundary. The stored procedure is the single source for the ordered active stop list used by the itinerary detail endpoint. A full integration run remains necessary to confirm installation-specific MySQL behavior and the end-to-end booking experience.")

    add_chapter(document, 6, "Conclusion and Future Enhancements")
    add_heading(document, "6.1 Conclusion", 2)
    add_body(document, "HeritageTrails demonstrates how a relational database can support a practical multi-city tourism workflow. Its seven-table model separates catalogue entities from route-to-stop and route-to-mode relationships; a stored procedure provides ordered active itinerary details; and triggers protect duplicate and capacity rules. The Express API and React frontend connect these database behaviors to tour discovery and booking. Source syntax and production frontend build checks passed during report preparation, while MySQL-backed integration remains a setup-dependent next verification step.")
    add_heading(document, "6.2 Current Limitations", 2)
    for item in [
        "There is no sign-in or email verification; booking lookup by email is not suitable for sensitive production records.",
        "The payment endpoint is a demonstration status update, not a payment processor.",
        "The application has no administrator CRUD interface for routes, landmarks, or capacity.",
        "A visitor selects one mode for an entire itinerary; stop-by-stop transport changes are not represented.",
        "The project does not manage guide dispatch, vehicle rental, bus operators, fuel, or live availability.",
    ]:
        add_bullet(document, item)
    add_heading(document, "6.3 Future Enhancements", 2)
    for item in [
        "Add authentication, verified contact ownership, role-based access, and an audit log.",
        "Integrate a sandbox payment provider with idempotent payment records and explicit transaction states.",
        "Build an administrative interface with safe validation and history-aware catalogue updates.",
        "Add automated MySQL integration tests for trigger behavior, date capacity, rollback, and concurrent booking attempts.",
        "Add route distance, map data, accessibility notes, current opening hours, and localized content with editorial review.",
        "Improve booking capacity handling for concurrent inserts using a transactional locking or reservation strategy.",
    ]:
        add_bullet(document, item)

    document.add_page_break()
    add_heading(document, "REFERENCES", 1)
    references = [
        "[1] HeritageTrails project source, README.md, product_requirements_document.md, schema.sql, seed.sql, and index.js. Project repository files, accessed for this report.",
        "[2] Oracle, “MySQL 8.0 Reference Manual,” https://dev.mysql.com/doc/refman/8.0/en/ (accessed September 2026).",
        "[3] OpenJS Foundation, “Node.js Documentation,” https://nodejs.org/docs/latest/api/ (accessed September 2026).",
        "[4] OpenJS Foundation, “Express - Node.js web application framework,” https://expressjs.com/ (accessed September 2026).",
        "[5] Meta Platforms, “React Documentation,” https://react.dev/ (accessed September 2026).",
        "[6] Vite Contributors, “Vite Guide,” https://vite.dev/guide/ (accessed September 2026).",
        "[7] Wikimedia Commons image attributions and license links are maintained in frontend/src/data/landmarkPhotoCredits.json and README.md. The report’s diagrams are original illustrations derived from the project schema and source.",
    ]
    for reference in references:
        p = document.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.3)
        p.paragraph_format.first_line_indent = Inches(-0.3)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(8)
        p.add_run(reference)

    document.add_page_break()
    add_heading(document, "APPENDIX A: REPRESENTATIVE SQL", 1)
    add_heading(document, "A.1 Ordered itinerary query", 2)
    add_code(document, """CALL GetItineraryDetails(1);
-- The procedure filters inactive records and orders by StopOrder.""")
    add_heading(document, "A.2 Active route summary", 2)
    add_code(document, """SELECT ItineraryID, Title, BasePrice, DurationHours
FROM Itineraries
WHERE IsActive = TRUE
ORDER BY Title;""")
    add_heading(document, "A.3 Booking lookup", 2)
    add_code(document, """SELECT BookingID, ItineraryID, TourModeID, TravelDate,
       GroupSize, VehicleCount, FinalPrice, PaymentStatus
FROM Bookings
WHERE CustomerEmail = ? AND IsActive = TRUE
ORDER BY TravelDate DESC, BookingDate DESC;""")
    add_heading(document, "A.4 Capacity calculation", 2)
    add_body(document, "For a selected option, the trigger obtains CapacityLimit and CapacityUnit. If CapacityUnit is VEHICLES, current usage is SUM(VehicleCount); otherwise current usage is SUM(GroupSize). The trigger compares current usage plus requested usage with the route/mode capacity for the booking date.")

    document.add_page_break()
    add_heading(document, "APPENDIX B: PROJECT VERIFICATION NOTES", 1)
    add_heading(document, "B.1 Local setup checklist", 2)
    for item in [
        "Create a new, empty MySQL database and execute schema.sql once.",
        "Execute seed.sql and verify city, landmark, route, and sample-booking records.",
        "Set local database credentials in .env without committing that file.",
        "Run `npm run check` and `npm --prefix frontend run build`.",
        "Start the API and frontend; browse a route and submit test bookings against a non-production database.",
        "Repeat capacity tests for walking, bus seats, and self-drive vehicle slots on the same travel date.",
    ]:
        add_bullet(document, item, numbered=True)
    add_heading(document, "B.2 Project scope note", 2)
    add_body(document, "Sample prices and entry fees are illustrative project data, not live market quotes. Transport options describe how a visitor explores a route; they do not represent rental, fuel, operator, or dispatch services. The booking status endpoint is for demonstration only. Before public deployment, add authentication, privacy controls, and production-grade payment and concurrency handling.")

    document.core_properties.title = "HeritageTrails DBMS Mini-Project Report"
    document.core_properties.subject = "Multi-city heritage tour planner database project"
    document.core_properties.author = "Likhitha and Keerthana Girish"
    document.core_properties.keywords = "HeritageTrails, DBMS, MySQL, React, Express"
    document.save(OUTPUT)
    shutil.rmtree(diagram_folder)
    print(OUTPUT)


def add_code(document, text):
    table = document.add_table(rows=1, cols=1)
    table.autofit = False
    table.columns[0].width = Inches(6.08)
    set_table_borders(table, "D8D6CD", "4")
    cell = table.cell(0, 0)
    shade(cell, "F4F1E9")
    set_cell_margins(cell, top=130, start=170, bottom=130, end=170)
    cell.text = ""
    for index, line in enumerate(text.splitlines()):
        p = cell.paragraphs[0] if index == 0 else cell.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        run = p.add_run(line)
        run.font.name = "Consolas"
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor.from_string(INK)
    document.add_paragraph().paragraph_format.space_after = Pt(1)


if __name__ == "__main__":
    build_report()
