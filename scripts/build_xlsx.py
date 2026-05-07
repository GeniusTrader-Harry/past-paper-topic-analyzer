"""Build a clean, structured Excel deliverable from parsed essays + topic tags.

Sheets produced:
  1. Coverage          — scope, sources, syllabus version
  2. Questions         — one row per essay sub-part, GROUPED by primary topic
  3. Frequency by Year — topic × year matrix with heatmap

ADAPTING FOR YOUR EXAM:
  - Edit TOPIC_ORDER below (15–25 buckets, syllabus-flow order, micro→macro).
  - Edit TAGS below to map (paper_id, q_num) → (primary, secondary_or_None).
    See examples/caie_9708_tags.py for a fully populated reference.
  - Edit OUT_XLSX filename and the SESSION_NAME mapping if your board uses
    different session codes.
  - The MICRO_TOPICS / MACRO_TOPICS split is just visual grouping; reset to
    a single group if your subject doesn't split neatly.

Defaults the deliverable should respect:
  - Frequency unit = question (not sub-part). Each (paper_id, q_num) counted
    ONCE under its primary topic.
  - Secondary topic is displayed in the Questions sheet but NOT counted in
    the Frequency by Year tally.
  - No "tricky" / characterization / command-word columns. Keep it clean.
"""
from __future__ import annotations

import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
ESSAYS_JSON = ROOT / "extracted" / "essays.json"
OUT_XLSX = ROOT / "9708_AS_P2_Section_BC_Topic_Frequency.xlsx"

# ---------------------------------------------------------------------------
# Topic taxonomy (inductive clusters, reconciled with the 9708 syllabus
# vocabulary). Order is roughly micro → macro, matching syllabus flow.
# ---------------------------------------------------------------------------
TOPIC_ORDER = [
    "PPC & opportunity cost",
    "Economic systems",
    "Public, private & free goods",
    "Merit & demerit goods",
    "Demand, supply & market equilibrium",
    "Elasticity",
    "Consumer & producer surplus",
    "Tax incidence & indirect taxes",
    "Price controls & subsidies",
    "Inequality & redistribution",
    "AD/AS, inflation & deflation",
    "Unemployment",
    "Economic growth",
    "Circular flow of income",
    "Monetary policy",
    "Fiscal policy",
    "Supply-side policy",
    "Balance of payments",
    "Exchange rates & terms of trade",
    "International trade & protectionism",
]

# ---------------------------------------------------------------------------
# Tags: (paper_id, q_num) → (primary_topic, secondary_topic_or_None)
# Tagged after reading every essay in chronological order.
# ---------------------------------------------------------------------------
TAGS: dict[tuple[str, int], tuple[str, str | None]] = {
    # FILL THIS IN with one entry per (paper_id, q_num) parsed by parse_essays.py.
    # Example shape — see examples/caie_9708_tags.py for a complete reference:
    #
    #     ("9708_s24_qp_22", 2): ("Inequality & redistribution", None),
    #     ("9708_s24_qp_22", 3): ("Merit & demerit goods", "Price controls & subsidies"),
    #
    # Slice below intentionally small; replace with your tagged set.
    ("9708_s21_qp_21", 2): ("Public, private & free goods", "Economic systems"),
    ("9708_s21_qp_21", 3): ("Elasticity", "Consumer & producer surplus"),
    ("9708_s21_qp_21", 4): ("Exchange rates & terms of trade", "Monetary policy"),

    ("9708_s21_qp_22", 2): ("Merit & demerit goods", "Price controls & subsidies"),
    ("9708_s21_qp_22", 3): ("Elasticity", None),
    ("9708_s21_qp_22", 4): ("AD/AS, inflation & deflation", "Monetary policy"),

    ("9708_s21_qp_23", 2): ("Elasticity", "Tax incidence & indirect taxes"),
    ("9708_s21_qp_23", 3): ("AD/AS, inflation & deflation", None),
    ("9708_s21_qp_23", 4): ("International trade & protectionism", None),

    ("9708_w21_qp_21", 2): ("PPC & opportunity cost", "Economic systems"),
    ("9708_w21_qp_21", 3): ("Price controls & subsidies", "Elasticity"),
    ("9708_w21_qp_21", 4): ("Exchange rates & terms of trade", "Balance of payments"),

    # ... (replace with your tagged set; see examples/caie_9708_tags.py)
}

SESSION_NAME = {"s": "May/June", "w": "Oct/Nov", "m": "Feb/March"}

# Index for ordered placement of topics on rows
TOPIC_INDEX = {t: i for i, t in enumerate(TOPIC_ORDER)}

# Group split for Macro/Micro headers
MICRO_TOPICS = set(TOPIC_ORDER[:10])
MACRO_TOPICS = set(TOPIC_ORDER[10:])


def topic_group(topic: str) -> str:
    return "Microeconomics" if topic in MICRO_TOPICS else "Macroeconomics"


# ---------------------------------------------------------------------------
# Styling helpers
# ---------------------------------------------------------------------------
HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
TITLE_FONT = Font(bold=True, size=16, color="1F4E78")
SUBTITLE_FONT = Font(italic=True, size=11, color="595959")

GROUP_HEADER_FILL = PatternFill("solid", fgColor="305496")
GROUP_HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)

# alternating tints applied per primary-topic block in Questions sheet
BAND_A = PatternFill("solid", fgColor="FFFFFF")
BAND_B = PatternFill("solid", fgColor="F2F7FC")
MICRO_FILL = PatternFill("solid", fgColor="E7EEF7")
MACRO_FILL = PatternFill("solid", fgColor="EAF2E6")

TOTAL_FILL = PatternFill("solid", fgColor="305496")
TOTAL_FONT = Font(bold=True, color="FFFFFF", size=11)

THIN = Side(border_style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAVY = Side(border_style="medium", color="305496")


def style_header_row(ws, row: int, last_col: int, height: int = 32) -> None:
    ws.row_dimensions[row].height = height
    for c in range(1, last_col + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(
            horizontal="center", vertical="center", wrap_text=True
        )
        cell.border = BORDER


def autosize(ws, widths: dict[int, int]) -> None:
    for col, w in widths.items():
        ws.column_dimensions[get_column_letter(col)].width = w


# ---------------------------------------------------------------------------
# Sheet builders
# ---------------------------------------------------------------------------
def build_coverage(ws, essays: list[dict]) -> None:
    ws.title = "Coverage"
    ws.sheet_view.showGridLines = False

    # Title
    ws.cell(row=1, column=1, value="CAIE 9708 — AS Paper 2")
    ws.cell(row=1, column=1).font = TITLE_FONT
    ws.merge_cells("A1:B1")
    ws.row_dimensions[1].height = 30

    ws.cell(row=2, column=1, value="Section B & C essay topic frequency, 2021–2025")
    ws.cell(row=2, column=1).font = SUBTITLE_FONT
    ws.merge_cells("A2:B2")

    rows = [
        ("Scope", "Section B and Section C essay questions only (data-response excluded)"),
        ("Years", "2021 – 2025"),
        ("Sessions", "May/June + Oct/Nov, all 3 variants; Feb/March (India), variant 2 only"),
        ("Papers", f"{len({e['paper_id'] for e in essays})} PDFs"),
        ("Essay questions", f"{len({(e['paper_id'], e['q_num']) for e in essays})} questions ({sum(len(e['parts']) for e in essays)} sub-parts: 8-mark (a) + 12-mark (b))"),
        ("Source", "papacambridge.com (mirror of CAIE released past papers)"),
        ("", ""),
        ("Syllabus change", "2021–2022 papers: 40-mark P2, Section B only (3 essay options, 1 chosen)."),
        ("", "2023–2025 papers: 60-mark P2, Section B (2 options) + Section C (2 options) — both included."),
        ("", ""),
        ("How to read", "'Frequency by Year' counts each essay question once under its primary topic."),
        ("", "'Questions' lists every sub-part grouped by primary topic, with full question text."),
        ("", "Where a question spans two topics, the secondary topic is captured but not counted in the frequency tally."),
    ]
    start = 4
    for i, (lhs, rhs) in enumerate(rows):
        r = start + i
        ws.cell(row=r, column=1, value=lhs)
        ws.cell(row=r, column=2, value=rhs)
        ws.cell(row=r, column=1).font = Font(bold=True, color="305496")
        ws.cell(row=r, column=1).alignment = Alignment(vertical="top")
        ws.cell(row=r, column=2).alignment = Alignment(vertical="top", wrap_text=True)
        ws.row_dimensions[r].height = 18
    autosize(ws, {1: 20, 2: 92})


def build_questions(ws, essays: list[dict]) -> None:
    ws.title = "Questions"
    ws.sheet_view.showGridLines = False

    headers = [
        "Primary topic", "Secondary topic",
        "Year", "Session", "Paper",
        "Section", "Q#", "Part", "Marks",
        "Question text",
    ]
    ws.append(headers)
    style_header_row(ws, 1, len(headers), height=34)

    # Build rows, then sort by primary-topic group (Micro/Macro), then topic
    # order, then year/session/variant for stable display.
    rows: list[dict] = []
    for e in essays:
        tag = TAGS.get((e["paper_id"], e["q_num"]))
        primary, secondary = tag if tag else ("UNTAGGED", None)
        for p in e["parts"]:
            full_text = p["text"]
            if e.get("lead_text") and p["part"] == "a":
                full_text = f"{e['lead_text']} — {full_text}"
            rows.append({
                "primary": primary,
                "secondary": secondary,
                "year": e["year"],
                "session_letter": e["session"],
                "session": SESSION_NAME[e["session"]],
                "paper": e["paper_id"].split("_qp_")[1],
                "section": e["section"],
                "q_num": e["q_num"],
                "part": p["part"],
                "marks": p["marks"],
                "text": full_text,
            })

    sess_order = {"s": 0, "w": 1, "m": 2}
    rows.sort(key=lambda x: (
        TOPIC_INDEX.get(x["primary"], 99),
        x["year"],
        sess_order.get(x["session_letter"], 9),
        x["paper"],
        x["q_num"],
        x["part"],
    ))

    # Write rows; alternate banding when primary topic changes
    use_band_b = False
    prev_topic: str | None = None
    for r_idx, row in enumerate(rows, start=2):
        if row["primary"] != prev_topic:
            use_band_b = not use_band_b
            prev_topic = row["primary"]
        fill = BAND_B if use_band_b else BAND_A

        ws.cell(row=r_idx, column=1, value=row["primary"])
        ws.cell(row=r_idx, column=2, value=row["secondary"] or "")
        ws.cell(row=r_idx, column=3, value=row["year"])
        ws.cell(row=r_idx, column=4, value=row["session"])
        c_paper = ws.cell(row=r_idx, column=5, value=row["paper"])
        c_paper.number_format = "@"  # force text
        ws.cell(row=r_idx, column=6, value=row["section"])
        ws.cell(row=r_idx, column=7, value=row["q_num"])
        ws.cell(row=r_idx, column=8, value=row["part"])
        ws.cell(row=r_idx, column=9, value=row["marks"])
        ws.cell(row=r_idx, column=10, value=row["text"])

        for c in range(1, len(headers) + 1):
            cell = ws.cell(row=r_idx, column=c)
            cell.fill = fill
            cell.border = BORDER
            if c == 10:  # question text
                cell.alignment = Alignment(vertical="top", wrap_text=True)
            elif c in (1, 2):  # topic columns — left
                cell.alignment = Alignment(vertical="top", horizontal="left", wrap_text=True)
                if c == 1:
                    cell.font = Font(bold=True, color="305496")
            else:
                cell.alignment = Alignment(vertical="top", horizontal="center")
        ws.row_dimensions[r_idx].height = 60

    last_row = len(rows) + 1
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{last_row}"
    autosize(ws, {
        1: 32, 2: 28, 3: 7, 4: 11, 5: 8,
        6: 9, 7: 6, 8: 6, 9: 7, 10: 75,
    })


def build_freq_year(ws, essays: list[dict]) -> None:
    ws.title = "Frequency by Year"
    ws.sheet_view.showGridLines = False
    years = sorted({e["year"] for e in essays})

    # Count once per (paper_id, q_num) using primary topic
    counted: set[tuple[str, int]] = set()
    counts: dict[str, dict[int, int]] = {t: {y: 0 for y in years} for t in TOPIC_ORDER}
    for e in essays:
        key = (e["paper_id"], e["q_num"])
        if key in counted:
            continue
        counted.add(key)
        primary = TAGS.get(key, ("UNTAGGED", None))[0]
        if primary in counts:
            counts[primary][e["year"]] += 1

    total_essays = len(counted)
    grand_year = {y: 0 for y in years}

    headers = ["Topic"] + [str(y) for y in years] + ["Total", "% of all"]
    ws.append(headers)
    style_header_row(ws, 1, len(headers), height=30)

    # Walk topics in two groups (Micro then Macro), with a banded group header row
    cur_row = 2
    for group_label, group_topics in [
        ("Microeconomics", [t for t in TOPIC_ORDER if t in MICRO_TOPICS]),
        ("Macroeconomics", [t for t in TOPIC_ORDER if t in MACRO_TOPICS]),
    ]:
        # group header row
        ws.cell(row=cur_row, column=1, value=group_label)
        for c in range(1, len(headers) + 1):
            cell = ws.cell(row=cur_row, column=c)
            cell.fill = GROUP_HEADER_FILL
            cell.font = GROUP_HEADER_FONT
            cell.alignment = Alignment(horizontal="left" if c == 1 else "center", vertical="center")
            cell.border = BORDER
        ws.row_dimensions[cur_row].height = 22
        cur_row += 1

        body_fill = MICRO_FILL if group_label == "Microeconomics" else MACRO_FILL
        for t in group_topics:
            row_total = sum(counts[t].values())
            for y in years:
                grand_year[y] += counts[t][y]
            pct = row_total / total_essays if total_essays else 0
            ws.cell(row=cur_row, column=1, value=t)
            for i, y in enumerate(years, start=2):
                ws.cell(row=cur_row, column=i, value=counts[t][y])
            ws.cell(row=cur_row, column=len(years) + 2, value=row_total)
            ws.cell(row=cur_row, column=len(years) + 3, value=pct)

            for c in range(1, len(headers) + 1):
                cell = ws.cell(row=cur_row, column=c)
                cell.fill = body_fill
                cell.border = BORDER
                if c == 1:
                    cell.alignment = Alignment(vertical="center", horizontal="left")
                    cell.font = Font(bold=True, color="333333", size=11)
                elif c == len(headers):
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                    cell.number_format = "0.0%"
                else:
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                if c == len(years) + 2:  # Total column — emphasis
                    cell.font = Font(bold=True, color="305496")
            ws.row_dimensions[cur_row].height = 20
            cur_row += 1

    # Totals row
    total_row = cur_row
    ws.cell(row=total_row, column=1, value="Total essay questions")
    for i, y in enumerate(years, start=2):
        ws.cell(row=total_row, column=i, value=grand_year[y])
    ws.cell(row=total_row, column=len(years) + 2, value=sum(grand_year.values()))
    ws.cell(row=total_row, column=len(years) + 3, value=1.0)
    for c in range(1, len(headers) + 1):
        cell = ws.cell(row=total_row, column=c)
        cell.fill = TOTAL_FILL
        cell.font = TOTAL_FONT
        cell.alignment = Alignment(
            horizontal="left" if c == 1 else "center", vertical="center"
        )
        cell.border = BORDER
        if c == len(headers):
            cell.number_format = "0.0%"
    ws.row_dimensions[total_row].height = 24

    # Heatmap on year columns + Total column
    year_first = get_column_letter(2)
    year_last = get_column_letter(len(years) + 1)
    total_col = get_column_letter(len(years) + 2)
    rule = ColorScaleRule(
        start_type="num", start_value=0, start_color="FFFFFF",
        mid_type="num", mid_value=3, mid_color="9DC3E6",
        end_type="max", end_color="1F4E78",
    )
    # apply only to the topic body rows (skip group headers + totals)
    body_ranges = []
    cur = 2
    for group_topics in [
        [t for t in TOPIC_ORDER if t in MICRO_TOPICS],
        [t for t in TOPIC_ORDER if t in MACRO_TOPICS],
    ]:
        cur += 1  # group header
        body_ranges.append((cur, cur + len(group_topics) - 1))
        cur += len(group_topics)
    for start_r, end_r in body_ranges:
        ws.conditional_formatting.add(
            f"{year_first}{start_r}:{year_last}{end_r}", rule
        )
        ws.conditional_formatting.add(
            f"{total_col}{start_r}:{total_col}{end_r}",
            ColorScaleRule(
                start_type="num", start_value=0, start_color="FFFFFF",
                mid_type="num", mid_value=8, mid_color="F4B183",
                end_type="max", end_color="C55A11",
            ),
        )

    ws.freeze_panes = "B2"
    autosize(ws, {1: 42, **{i: 9 for i in range(2, len(years) + 2)},
                  len(years) + 2: 9, len(years) + 3: 11})


# ---------------------------------------------------------------------------
def main() -> None:
    essays = json.loads(ESSAYS_JSON.read_text())
    # sanity: every essay has a tag
    untagged = [(e["paper_id"], e["q_num"]) for e in essays if (e["paper_id"], e["q_num"]) not in TAGS]
    if untagged:
        print(f"WARNING: {len(untagged)} essays untagged:")
        for u in untagged[:10]:
            print(" ", u)

    wb = Workbook()
    build_coverage(wb.active, essays)
    build_questions(wb.create_sheet(), essays)
    build_freq_year(wb.create_sheet(), essays)
    wb.save(OUT_XLSX)
    print(f"Wrote {OUT_XLSX} ({OUT_XLSX.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
