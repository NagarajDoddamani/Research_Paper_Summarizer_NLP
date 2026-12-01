"""Draw the paper's architecture figure from labeled boxes and connectors."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "system_architecture.png"
WIDTH, HEIGHT = 2300, 1180
INK = "#18212B"
BLUE = "#315F8C"
PALE = "#F4F7FA"
WHITE = "#FFFFFF"
MUTED = "#4B5B6B"


def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
             else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    )
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def centered_text(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int],
                  lines: list[str], fonts: list[ImageFont.FreeTypeFont],
                  colors: list[str] | None = None, gap: int = 7) -> None:
    colors = colors or [INK] * len(lines)
    heights = [draw.textbbox((0, 0), line, font=font)[3] - draw.textbbox((0, 0), line, font=font)[1]
               for line, font in zip(lines, fonts)]
    total = sum(heights) + gap * (len(lines) - 1)
    y = (box[1] + box[3] - total) // 2
    for line, font, color, height in zip(lines, fonts, colors, heights):
        draw.text(((box[0] + box[2]) // 2, y), line, font=font, fill=color, anchor="ma")
        y += height + gap


def arrow(draw: ImageDraw.ImageDraw, points: list[tuple[int, int]], color: str = INK,
          width: int = 7, head: int = 22) -> None:
    draw.line(points, fill=color, width=width, joint="curve")
    x, y = points[-1]
    px, py = points[-2]
    if abs(x - px) > abs(y - py):
        direction = 1 if x > px else -1
        triangle = [(x, y), (x - direction * head, y - head // 2),
                    (x - direction * head, y + head // 2)]
    else:
        direction = 1 if y > py else -1
        triangle = [(x, y), (x - head // 2, y - direction * head),
                    (x + head // 2, y - direction * head)]
    draw.polygon(triangle, fill=color)


def box(draw: ImageDraw.ImageDraw, bounds: tuple[int, int, int, int],
        title: str, subtitle: str | None = None, *, outline: str = INK,
        fill: str = PALE, title_size: int = 43, subtitle_size: int = 31) -> None:
    draw.rounded_rectangle(bounds, radius=14, fill=fill, outline=outline, width=5)
    lines = [title] + ([subtitle] if subtitle else [])
    fonts = [get_font(title_size, bold=True)] + ([get_font(subtitle_size)] if subtitle else [])
    colors = [INK] + ([MUTED] if subtitle else [])
    centered_text(draw, bounds, lines, fonts, colors, gap=8)


def main() -> None:
    image = Image.new("RGB", (WIDTH, HEIGHT), WHITE)
    draw = ImageDraw.Draw(image)

    upload = (900, 28, 1400, 128)
    extract = (400, 188, 1900, 310)
    preprocess = (400, 355, 1900, 485)
    tfidf = (230, 550, 1040, 700)
    textrank = (1260, 550, 2070, 700)
    select = (650, 755, 1650, 850)
    display = (710, 890, 1590, 980)
    report = (700, 1030, 1600, 1130)
    reference = (20, 740, 370, 850)
    rouge = (20, 915, 370, 1035)

    # Main vertical path.
    arrow(draw, [(1150, upload[3]), (1150, extract[1])])
    arrow(draw, [(1150, extract[3]), (1150, preprocess[1])])

    # Split from preprocessing into the two ranking approaches.
    split_y = 515
    draw.line([(1150, preprocess[3]), (1150, split_y)], fill=INK, width=7)
    draw.line([(635, split_y), (1665, split_y)], fill=INK, width=7)
    arrow(draw, [(635, split_y), (635, tfidf[1])])
    arrow(draw, [(1665, split_y), (1665, textrank[1])])

    # Rejoin both methods before sentence selection.
    merge_y = 730
    draw.line([(635, tfidf[3]), (635, merge_y)], fill=INK, width=7)
    draw.line([(1665, textrank[3]), (1665, merge_y)], fill=INK, width=7)
    draw.line([(635, merge_y), (1665, merge_y)], fill=INK, width=7)
    arrow(draw, [(1150, merge_y), (1150, select[1])])
    arrow(draw, [(1150, select[3]), (1150, display[1])])
    arrow(draw, [(1150, display[3]), (1150, report[1])])

    # Optional reference path feeds evaluation and then the reported metrics.
    arrow(draw, [(195, reference[3]), (195, rouge[1])], color=BLUE)
    arrow(draw, [(rouge[2], 975), (545, 975), (545, 1080), (report[0], 1080)], color=BLUE)

    box(draw, upload, "PDF upload", fill=WHITE, title_size=44)
    box(draw, extract, "PDF text extraction", "PyMuPDF • page text • metadata title • page and word counts")
    box(draw, preprocess, "Sentence preprocessing", "NLTK sentence and word tokenization • normalization • English stopword removal",
        title_size=42, subtitle_size=30)
    box(draw, tfidf, "TF-IDF summarizer", "Sentence vectors • summed TF-IDF weights", title_size=40, subtitle_size=30)
    box(draw, textrank, "TextRank summarizer", "Sentence similarity graph • weighted PageRank", title_size=40, subtitle_size=30)
    box(draw, select, "Select top-k sentences; restore source order", fill=WHITE, title_size=37)
    box(draw, display, "Display summary • download TXT", fill=WHITE, title_size=38)
    box(draw, report, "Report runtime, word count, compression", fill=WHITE, title_size=36)
    box(draw, reference, "Optional user-supplied", "reference summary", outline=BLUE, fill="#F1F6FB",
        title_size=29, subtitle_size=29)
    box(draw, rouge, "ROUGE-1 • ROUGE-2", "ROUGE-L evaluation", outline=BLUE, fill="#F1F6FB",
        title_size=28, subtitle_size=28)

    image.save(OUTPUT, format="PNG", dpi=(330, 330), optimize=True)
    print(f"Created {OUTPUT} ({WIDTH} × {HEIGHT} px)")


if __name__ == "__main__":
    main()
