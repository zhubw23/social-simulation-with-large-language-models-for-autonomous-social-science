"""Reproduce Figure 2 from data/classification.csv using Python and ReportLab.

Run python code/plot_figure2.py from the package root. The default output is
generated/figure2.pdf. Use --output to select a different PDF path.
"""

import argparse
import csv
import os
from collections import Counter
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas


CODE = Path(__file__).resolve().parent
CLASSIFICATION = CODE.parent / "data" / "classification.csv"
DEFAULT_PDF = CODE.parent / "generated" / "figure2.pdf"
WIDTH, HEIGHT = 506, 474
INK = HexColor("#202731")
SECONDARY = HexColor("#455360")
BAR = HexColor("#365D80")
RULE = HexColor("#D5DFE7")


def font_names():
    """Use local Arial when available, otherwise a built-in PDF font."""
    folders = [CODE / "fonts"]
    if os.environ.get("WINDIR"):
        folders.append(Path(os.environ["WINDIR"]) / "Fonts")
    for folder in folders:
        regular, bold = folder / "arial.ttf", folder / "arialbd.ttf"
        if regular.is_file() and bold.is_file():
            pdfmetrics.registerFont(TTFont("Arial", str(regular)))
            pdfmetrics.registerFont(TTFont("Arial-Bold", str(bold)))
            return "Arial", "Arial-Bold"
    return "Helvetica", "Helvetica-Bold"


REGULAR, BOLD = font_names()


def read_table():
    """Count each distinct included publication once, ordered by Table 1 row."""
    fields = ("domain", "in_table1", "research_direction", "table1_row",
              "citation_key", "screening_row")
    with CLASSIFICATION.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(fields).difference(reader.fieldnames or ())
        if missing:
            raise ValueError(f"Missing CSV fields: {', '.join(sorted(missing))}")
        records = [tuple((row[name] or "").strip() for name in fields) for row in reader]

    frequencies = Counter(row[0] for row in records)
    if len(records) != 135 or len(frequencies) != 16 or not all(frequencies):
        raise ValueError("Expected 135 classified publications across 16 domains.")
    top_six = {domain for domain, _ in frequencies.most_common(6)}
    ids, citations = set(), set()
    labels, counts = {}, Counter()
    for domain, include, direction, number, key, screen_id in records:
        if not screen_id or screen_id in ids:
            raise ValueError(f"Missing or duplicate screening row: {screen_id}")
        ids.add(screen_id)
        if include != ("Yes" if domain in top_six else "No"):
            raise ValueError(f"Check the inclusion flag for screening row {screen_id}.")
        if include == "No":
            continue
        if not key or key in citations:
            raise ValueError(f"Missing or duplicate Table 1 citation key: {key}")
        citations.add(key)
        if not direction or not number.isdecimal():
            raise ValueError(f"Missing Table 1 assignment for {key}.")
        number = int(number)
        if labels.setdefault(number, (domain, direction)) != (domain, direction):
            raise ValueError(f"Inconsistent labels for Table 1 row {number}.")
        counts[number] += 1

    if len(citations) != 113 or set(labels) != set(range(1, 37)):
        raise ValueError("Expected 113 publications in Table 1 rows 1 to 36.")
    domains = {}
    for number in sorted(labels):
        domain, direction = labels[number]
        domains.setdefault(domain, []).append((direction, counts[number]))
    if len(set(labels.values())) != 36 or any(len(entries) != 6 for entries in domains.values()):
        raise ValueError("Expected six distinct research directions per domain.")
    return domains


def draw_text(chart, x, y, text, size, *, bold=False, colour=INK, align="left"):
    chart.setFillColor(colour)
    chart.setFont(BOLD if bold else REGULAR, size)
    draw = chart.drawRightString if align == "right" else chart.drawString
    draw(x, y, text)


def wrap_label(text, width, size):
    lines = [""]
    for word in text.split():
        candidate = f"{lines[-1]} {word}".strip()
        if lines[-1] and pdfmetrics.stringWidth(candidate, REGULAR, size) > width:
            lines.append(word)
        else:
            lines[-1] = candidate
    if len(lines) > 2:
        raise ValueError(f"Direction label takes more than two lines: {text}")
    return lines


def draw_bar(chart, x, y, length, thickness):
    chart.setFillColor(BAR)
    chart.rect(x, y, length, thickness, fill=1, stroke=0)


def plot(domains, output):
    chart = Canvas(str(output), pagesize=(WIDTH, HEIGHT), invariant=1)
    chart.setTitle("Coverage of the publications listed in Table 1")
    chart.setSubject("Publication counts across six domains and 36 research directions")
    totals = {domain: sum(count for _, count in directions) for domain, directions in domains.items()}
    draw_text(chart, 3, 457, "a  Publications by domain", 11, bold=True)
    draw_text(chart, 503, 457, f"{sum(totals.values())} publications in Table 1", 8, colour=SECONDARY, align="right")
    domain_scale = 357 / max(totals.values())
    chart.setStrokeColor(RULE)
    chart.setLineWidth(0.6)
    chart.line(111, 350, 111, 441)
    for index, (domain, count) in enumerate(totals.items()):
        y = 432 - 15 * index
        draw_text(chart, 5, y, domain, 9)
        length = count * domain_scale
        draw_bar(chart, 111, y - 1, length, 9)
        draw_text(chart, 116 + length, y, str(count), 8.5, bold=True)

    draw_text(chart, 3, 322, "b  Publications by research direction", 11, bold=True)
    direction_scale = 46 / max(count for directions in domains.values() for _, count in directions)
    for index, (domain, directions) in enumerate(domains.items()):
        x = 4 + (index % 2) * 257
        top = 301 - (index // 2) * 102
        draw_text(chart, x, top, domain, 9, bold=True)
        chart.setStrokeColor(RULE)
        chart.line(x, top - 5, x + 240, top - 5)
        for row, (direction, count) in enumerate(directions):
            y = top - 16 - row * 13.5
            lines = wrap_label(direction, 173, 7.4)
            for line_index, label in enumerate(lines):
                label_y = y + (3.4 if len(lines) == 2 else 0) - line_index * 7.5
                draw_text(chart, x, label_y, label, 7.4)
            draw_bar(chart, x + 178, y - 0.6, count * direction_scale, 6)
            draw_text(chart, x + 240, y, str(count), 7.7, bold=True, align="right")
    chart.showPage()
    chart.save()
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build Figure 2 from the classification CSV.")
    parser.add_argument("--output", type=Path, default=DEFAULT_PDF, help="Output PDF path")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".pdf":
        parser.error("--output must name a PDF file.")
    domains = read_table()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    totals = plot(domains, args.output)
    for domain, total in totals.items():
        print(f"{domain}: {total}")
    print(f"Total: {sum(totals.values())} publications")
    print(f"Saved {args.output.name} using {REGULAR}.")
