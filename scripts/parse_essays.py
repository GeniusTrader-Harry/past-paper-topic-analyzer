"""Parse essay-style questions from past-paper text dumps into structured JSON.

Currently configured for CAIE 9708 (AS Economics) Paper 2 Section B/C, but the
patterns are obvious to swap. The defaults below worked for that exam after a
clean pdftotext extraction. Adapt these to your case:

  * PAPER_RE      — filename → (session_letter, year, variant)
  * SECTION_RE    — section header line ("Section B" / "Section C" etc.)
  * QNUM_RE       — top-level question numbers (here "[2-5]")
  * PART_RE       — sub-part markers ("(a)", "(b)")
  * MARK_RE       — marks indicators ("[8]", "[12]")
  * clean()       — page-footer / copyright / artifact filters

PITFALLS BAKED IN (do not remove without thinking):
  1. Question header may be `2  (a) ...` on ONE line — the inline-part case
     is detected via QNUM_INLINE_PART_RE and rewritten into a synthetic
     `(a) ...` line so the part-splitting loop sees it.
  2. Mark markers `[N]` may appear on a continuation line, not the part line.
     Use re.search on the JOINED part text after page-number cleanup.
  3. Bare page numbers (single digits alone on a line) leak into part text
     from page transitions. clean() filters them.
  4. UCLES / paper-code / "Turn over" / "BLANK PAGE" / copyright tail —
     stripped in clean().
  5. After parsing, callers should ASSERT every essay has the expected shape
     (e.g. parts == ['a','b'], marks == [8,12]). Bugs are silent otherwise.

Output JSON shape (one record per essay question):
  {paper_id, year, session, variant, section, q_num,
   lead_text, parts: [{part, marks, text}]}
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "extracted" / "essays_only"
OUT = ROOT / "extracted" / "essays.json"

PAPER_RE = re.compile(r"9708_([smw])(\d{2})_qp_2(\d)\.txt$")
SECTION_RE = re.compile(r"^\s*Section\s+([BC])\s*$", re.M)
# A question starts at left margin: bare digit (2-5) optionally followed by
# spaces then either lead-in text or "(a)".
QNUM_RE = re.compile(r"^(?P<num>[2-5])\s+(?P<rest>.*)$")
PART_RE = re.compile(r"^\s*\((?P<letter>[ab])\)\s+(?P<rest>.*)$")
MARK_RE = re.compile(r"\[(\d+)\]\s*$")


def clean(text: str) -> str:
    # collapse whitespace, strip page footers / blank lines
    out_lines = []
    for ln in text.splitlines():
        s = ln.strip()
        if not s:
            continue
        # drop UCLES / page artifacts
        if s.startswith("© UCLES") or s.startswith("BLANK PAGE"):
            continue
        if re.match(r"^9708/\d{2}/[A-Z]/[A-Z]/\d{2}", s):
            continue
        if "[Turn over" in s:
            continue
        if "Permission to reproduce" in s:
            continue
        if re.fullmatch(r"\d{1,2}", s):  # bare page number
            continue
        out_lines.append(s)
    # join with single spaces, then collapse multiple spaces
    return re.sub(r"\s+", " ", " ".join(out_lines)).strip()


QNUM_INLINE_PART_RE = re.compile(
    r"^(?P<num>[2-5])\s+\((?P<letter>[ab])\)\s+(?P<rest>.*)$"
)


def parse_section(section_text: str, section_letter: str) -> list[dict]:
    """Parse a Section B or C block into question records."""
    lines = section_text.splitlines()
    # Locate question boundaries by left-margin digit
    questions: list[tuple[int, list[str]]] = []
    current: list[str] = []
    current_num: int | None = None
    for ln in lines:
        m = QNUM_RE.match(ln)
        if m and not ln.lstrip().startswith("("):
            if current_num is not None:
                questions.append((current_num, current))
            current_num = int(m.group("num"))
            # If this line ALSO contains "(a)" or "(b)" inline, normalise it
            # by emitting a synthetic line that PART_RE will match.
            inline = QNUM_INLINE_PART_RE.match(ln)
            if inline:
                # split into [no-lead] + part-line
                current = [f"({inline.group('letter')}) {inline.group('rest')}"]
            else:
                current = [m.group("rest")]  # lead text without the digit
        else:
            if current_num is not None:
                current.append(ln)
    if current_num is not None:
        questions.append((current_num, current))

    results = []
    for qnum, qlines in questions:
        # find first part line
        a_idx = next(
            (i for i, ln in enumerate(qlines) if PART_RE.match(ln)),
            None,
        )
        if a_idx is None:
            continue
        lead_lines = qlines[:a_idx]
        lead_text = clean("\n".join(lead_lines))

        # split parts on (a) / (b)
        parts_lines: list[tuple[str, list[str]]] = []
        cur_letter = None
        cur_chunk: list[str] = []
        for ln in qlines[a_idx:]:
            mp = PART_RE.match(ln)
            if mp:
                if cur_letter is not None:
                    parts_lines.append((cur_letter, cur_chunk))
                cur_letter = mp.group("letter")
                cur_chunk = [mp.group("rest")]
            else:
                if cur_letter is not None:
                    cur_chunk.append(ln)
        if cur_letter is not None:
            parts_lines.append((cur_letter, cur_chunk))

        parts: list[dict] = []
        for letter, chunk in parts_lines:
            full = clean("\n".join(chunk))
            # strip "OR" / "EITHER" tails that bleed in from next question
            full = re.sub(r"\s+(OR|EITHER)\s*$", "", full).strip()
            mm = MARK_RE.search(full)
            marks = int(mm.group(1)) if mm else None
            text = MARK_RE.sub("", full).strip()
            parts.append({"part": letter, "marks": marks, "text": text})

        results.append(
            {
                "section": section_letter,
                "q_num": qnum,
                "lead_text": lead_text or None,
                "parts": parts,
            }
        )
    return results


def parse_paper(path: Path) -> list[dict]:
    m = PAPER_RE.search(path.name)
    if not m:
        return []
    session_letter, yy, variant = m.group(1), m.group(2), m.group(3)
    year = 2000 + int(yy)
    paper_id = path.stem  # e.g. 9708_s24_qp_22

    raw = path.read_text(encoding="utf-8", errors="ignore")

    # Split the raw text on "Section B" / "Section C" headers
    # Find positions of section headers (require own line of text)
    matches = list(SECTION_RE.finditer(raw))
    blocks: list[tuple[str, str]] = []  # (section_letter, text)
    for i, mh in enumerate(matches):
        letter = mh.group(1)
        start = mh.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(raw)
        blocks.append((letter, raw[start:end]))

    essays: list[dict] = []
    for section_letter, block_text in blocks:
        for q in parse_section(block_text, section_letter):
            essays.append(
                {
                    "paper_id": paper_id,
                    "year": year,
                    "session": session_letter,
                    "variant": int(variant),
                    **q,
                }
            )
    return essays


def main() -> None:
    all_essays: list[dict] = []
    files = sorted(SRC.glob("9708_*.txt"))
    for f in files:
        essays = parse_paper(f)
        all_essays.extend(essays)
        print(f"{f.name}: {len(essays)} essays")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(all_essays, indent=2, ensure_ascii=False))
    print(f"\nTotal: {len(all_essays)} essays from {len(files)} papers → {OUT}")


if __name__ == "__main__":
    main()
