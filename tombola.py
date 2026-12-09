"""Generate printable Italian tombola cards, six per A4 landscape page."""

from io import BytesIO
from random import Random

from PIL import Image, ImageOps
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

MAX_CARDS = 1200
COLUMN_NUMBERS = (
    range(1, 10),
    *(range(start, start + 10) for start in range(10, 80, 10)),
    range(80, 91),
)


def generate_sheet(rng):
    # Start with one number per card and column. The remaining 36
    # numbers are dealt in rotation so each card gets six more.
    column_counts = [[1] * 9 for _ in range(6)]
    card_order = rng.sample(range(6), 6)
    columns = rng.sample(range(9), 9)
    next_card = 0
    for column in columns:
        for _ in range(len(COLUMN_NUMBERS[column]) - 6):
            card_index = card_order[next_card % 6]
            column_counts[card_index][column] += 1
            next_card += 1

    cards = [[[None] * 9 for _ in range(3)] for _ in range(6)]
    row_counts = [[0] * 3 for _ in range(6)]
    for column in columns:
        numbers = rng.sample(list(COLUMN_NUMBERS[column]), len(COLUMN_NUMBERS[column]))
        offset = 0
        for card_index, counts in enumerate(column_counts):
            count = counts[column]
            rows = rng.sample(range(3), 3)
            rows.sort(key=row_counts[card_index].__getitem__)
            for row, number in zip(sorted(rows[:count]), sorted(numbers[offset:offset + count])):
                cards[card_index][row][column] = number
                row_counts[card_index][row] += 1
            offset += count
    return cards


def read_logo(data):
    if data is None:
        return None

    with Image.open(BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as image:
        if image.width * image.height > 16_000_000:
            raise ValueError("Il logo deve avere al massimo 16 megapixel.")
        corrected = ImageOps.exif_transpose(image)
        corrected.thumbnail((800, 800))
        return ImageReader(corrected.convert("RGBA"))


def draw_card(pdf, card, index, x, y, width, title, logo):
    row_height = 42
    header_height = 37
    grid_height = 3 * row_height
    height = grid_height + header_height
    cell_width = width / 9

    pdf.setStrokeColor(HexColor("#175829"))
    pdf.setLineWidth(1)
    pdf.rect(x, y, width, height)
    pdf.line(x, y + grid_height, x + width, y + grid_height)
    pdf.setLineWidth(0.55)
    for row in (1, 2):
        pdf.line(x, y + row * row_height, x + width, y + row * row_height)
    for column in range(1, 9):
        line_x = x + column * cell_width
        pdf.line(line_x, y, line_x, y + grid_height)

    header_y = y + grid_height
    if logo is not None:
        pdf.drawImage(logo, x + 5, header_y + 3, 43, 31,
                      preserveAspectRatio=True, anchor="w", mask="auto")
    pdf.setFillColor(HexColor("#9C3535"))
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawRightString(x + width - 10, header_y + 13, str(index))

    pdf.setFillColor(HexColor("#672121"))
    if title:
        font = "Helvetica-Bold"
        title_size = min(16, (width - 118) / pdf.stringWidth(title, font, 1))
        pdf.setFont(font, title_size)
        pdf.drawCentredString(x + width / 2, header_y + 18 - title_size * 0.32, title)

    pdf.setFont("Helvetica-Bold", 23)
    for row, cells in enumerate(card):
        baseline = y + (2.5 - row) * row_height - 8
        for column, number in enumerate(cells):
            if number is not None:
                pdf.drawCentredString(x + (column + 0.5) * cell_width, baseline, str(number))


def generate_pdf(count, seed, title="", logo_bytes=None):
    if not 1 <= count <= MAX_CARDS:
        raise ValueError(f"Scegli un numero di cartelle tra 1 e {MAX_CARDS}.")
    logo = read_logo(logo_bytes)
    rng = Random(seed)
    page_width, page_height = landscape(A4)
    buffer = BytesIO()
    pdf = Canvas(buffer, pagesize=(page_width, page_height), invariant=1)
    pdf.setTitle(title or "Cartelle della tombola")
    margin_x = 45
    gap_x = 33
    card_width = (page_width - 2 * margin_x - gap_x) / 2
    seen = set()

    for first_card in range(0, count, 6):
        remaining = min(6, count - first_card)
        while True:
            cards = generate_sheet(rng)[:remaining]
            signatures = {tuple(tuple(row) for row in card) for card in cards}
            if signatures.isdisjoint(seen):
                seen.update(signatures)
                break
        for position, card in enumerate(cards):
            row, column = divmod(position, 2)
            x = margin_x + column * (card_width + gap_x)
            y = page_height - 32 - 163 - row * 182
            draw_card(pdf, card, first_card + position + 1, x, y, card_width, title, logo)
        pdf.showPage()

    pdf.save()
    return buffer.getvalue()
