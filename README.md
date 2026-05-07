# past-paper-topic-analyzer

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Built with Claude Code](https://img.shields.io/badge/Built_with-Claude_Code-orange)](https://claude.com/claude-code)
[![Skills format](https://img.shields.io/badge/Agent_Skills-compatible-blue)](https://agentskills.io)

> **Hand Claude a five-year window of past exam papers and get back an opinionated, clean Excel showing which topics actually recur — and which are noise.** Inductive topic clustering driven by an end-to-end read of every question, not mechanical syllabus mapping. Built from a real CAIE 9708 run with every parser pitfall already fixed.

## Why this exists

Most "past paper analysis" online is one of two flavours: (a) PDFs of mark schemes someone scanned, or (b) a textbook author claiming "elasticity always comes up". Neither tells you, *for the actual paper my friend is sitting in three months*, what the recurrence pattern looks like — and neither shows their work.

This skill flips it:

- **Inductive, not mechanical.** Claude reads every essay end-to-end before assigning any tags. Topic clusters emerge from the questions themselves and are then reconciled to the syllabus vocabulary — not the other way around.
- **Counts questions, not sub-parts.** A single essay with parts (a) and (b) is one topic exposure, not two. The headline frequency table reflects that.
- **Cross-topic essays get a secondary tag** — recorded in the questions sheet but excluded from the headline frequency tally, so percentages don't double-count.
- **The deliverable is what gets shared.** The user's friend opens an Excel with three sheets: a one-screen Coverage page, the full question list grouped by topic, and a topic × year frequency heatmap. No "tricky question" annotations, no command-word columns, no analytical scaffolding. Plain.
- **Pitfalls are baked in.** The CAIE 9708 build hit four parser bugs and one scope-clarification mistake. They're documented in `SKILL.md` and patched in the scripts so the next run skips all five.

It's designed for someone who needs a defensible answer to "what should my friend revise first" — not ambient curiosity.

## What you get

A single `.xlsx`, three sheets:

<details>
<summary>📊 Click to expand — sample Frequency by Year sheet (CAIE 9708 AS P2 essays)</summary>

```
Topic                                   2021  2022  2023  2024  2025   Total   % of all
─── Microeconomics ─────────────────────────────────────────────────────────────────────
  PPC & opportunity cost                  3     4     1     3     3       14    11.1%
  Economic systems                        1     0     1     0     0        2     1.6%
  Public, private & free goods            1     1     2     1     3        8     6.3%
  Merit & demerit goods                   1     2     1     2     1        7     5.6%
  Demand, supply & market equilibrium     1     0     2     3     2        8     6.3%
  Elasticity                              5     4     4     2     2       17    13.5%  ← top
  Consumer & producer surplus             0     0     1     0     1        2     1.6%
  Tax incidence & indirect taxes          1     1     0     1     0        3     2.4%
  Price controls & subsidies              1     0     1     0     1        3     2.4%
  Inequality & redistribution             0     0     1     2     1        4     3.2%
─── Macroeconomics ─────────────────────────────────────────────────────────────────────
  AD/AS, inflation & deflation            4     1     3     3     3       14    11.1%
  Unemployment                            0     0     1     2     1        4     3.2%
  Economic growth                         0     0     0     2     1        3     2.4%
  Circular flow of income                 0     0     2     1     1        4     3.2%
  Monetary policy                         0     1     1     0     0        2     1.6%
  Fiscal policy                           0     0     1     1     2        4     3.2%
  Supply-side policy                      0     0     0     0     0        0     0.0%
  Balance of payments                     0     2     1     0     2        5     4.0%
  Exchange rates & terms of trade         2     3     3     2     3       13    10.3%
  International trade & protectionism     1     2     2     3     1        9     7.1%
─── Total essay questions ──────────────  21    21    28    28    28      126   100%
```

In Excel, the year columns get a heatmap colour-scale (lighter = colder, darker = hotter), the Total column gets a separate orange-tinted scale, and the Micro/Macro group rows are colour-coded for at-a-glance scanning. The top four topics — Elasticity, PPC, AD/AS, Exchange rates — together account for ~46% of all essays.

</details>

The Questions sheet contains every essay sub-part (252 rows for the CAIE example) grouped by primary topic, with full question text, year, session, paper code, marks, and secondary topic for cross-cutting questions. Wrapped, banded, autofilter on, frozen header.

## How it works

```mermaid
flowchart TD
    A[User asks for past-paper<br/>topic analysis] --> B[AskUserQuestion:<br/>board · level · papers · sections<br/>· years · tagging philosophy]
    B --> C[Probe ONE URL on<br/>public mirror<br/>papacambridge / xtremepapers / pmt]
    C -->|404 or non-PDF| C2[Try alternate mirrors<br/>before sweeping]
    C -->|✓ %PDF| D[scripts/download_papers.sh<br/>idempotent sweep with magic-byte<br/>validation]
    D --> E[pdftotext -layout<br/>per PDF]
    E --> F[awk: strip to relevant section<br/>drops data-response, copyright,<br/>blank pages — ~70% slimmer]
    F --> G[Claude reads every question<br/>end-to-end, chronological order]
    G --> H[Settle on 15-25 topic buckets<br/>inductive → reconciled to syllabus<br/>· grouped by Micro / Macro]
    H --> I[scripts/parse_essays.py<br/>→ essays.json with assertions]
    I --> J[Tag dict:<br/>paper_id, q_num →<br/>primary, secondary or None]
    J --> K[scripts/build_xlsx.py<br/>3 sheets, heatmap,<br/>topic-grouped Questions]
    K --> L[📈 Clean Excel]
```

The orange-shaded steps (B, C, F, G, H) are LLM judgement; everything else is scripted.

## Install (Claude Code)

```bash
git clone https://github.com/GeniusTrader-Harry/past-paper-topic-analyzer.git \
  ~/.claude/skills/past-paper-topic-analyzer
```

The skill auto-loads when Claude Code detects relevant phrasing — *"past paper analysis"*, *"topic frequency"*, *"which topics show up most often"*, *"build a revision priority list"*. Or invoke it explicitly:

```
/past-paper-topic-analyzer
```

**Prerequisites:** Python 3.9+, `pdftotext` (poppler), `openpyxl`. Install poppler:

```bash
brew install poppler           # macOS
# or
sudo apt install poppler-utils # Debian/Ubuntu
```

## Customisation

The skill ships configured for **CAIE 9708 AS Paper 2 essays** as the worked example. Tune for your exam:

| What | Where |
|---|---|
| URL mirror + filename pattern | `BASE`, `SUBJECT_CODE`, `PAPER_NUM` in [scripts/download_papers.sh](scripts/download_papers.sh) |
| Sessions / variants / year range | `YEARS`, `SESSIONS`, `VARIANTS` in same file |
| Question-number range, section headers, mark format | `QNUM_RE`, `SECTION_RE`, `PART_RE`, `MARK_RE` in [scripts/parse_essays.py](scripts/parse_essays.py) |
| Page-footer / copyright filters | `clean()` in same file |
| Topic taxonomy (15–25 buckets, syllabus order) | `TOPIC_ORDER` in [scripts/build_xlsx.py](scripts/build_xlsx.py) |
| Question-to-topic tags | `TAGS` in same file (see [examples/caie_9708_tags.py](examples/caie_9708_tags.py) for full reference) |
| Micro / Macro group split | `MICRO_TOPICS` slice in same file (use single group if subject doesn't split) |
| Output filename + session names | `OUT_XLSX`, `SESSION_NAME` |

The skill body in [SKILL.md](SKILL.md) tells Claude where to look when adapting.

## What's in this repo

| File | Role |
|---|---|
| [SKILL.md](SKILL.md) | The skill body — Claude reads this when invoked. Workflow, pitfalls, defaults, worked example. |
| [scripts/download_papers.sh](scripts/download_papers.sh) | Probe-then-sweep template. Validates `%PDF` magic bytes, idempotent re-runs, logs to `_download_log.txt`. |
| [scripts/parse_essays.py](scripts/parse_essays.py) | Robust PDF-text → JSON parser with the four documented pitfall fixes (inline `(a)`, page-number leak, mark markers on continuation lines, syllabus-version differences). |
| [scripts/build_xlsx.py](scripts/build_xlsx.py) | Clean Excel builder — Coverage / Questions / Frequency by Year, with topic banding, heatmap, frozen panes, autofilter. |
| [examples/caie_9708_tags.py](examples/caie_9708_tags.py) | Reference shape for a populated tag dict. Copy + adapt. |
| [.gitignore](.gitignore) | Excludes PDFs (copyright), `extracted/`, generated `.xlsx`. |

## Limitations and honest caveats

- **Tagging is judgement, not automation.** Claude reads every question and assigns topics by hand. For 100+ essays this takes real attention — that's the whole *point*, but if you wanted a one-click tool, this isn't it.
- **Parser is exam-format-specific.** The regexes work for CAIE 9708 essay format (Section B/C, questions 2–5, parts (a)/(b), marks `[8]`/`[12]`). Other formats need adaptation. Edexcel / AQA / IB / AP all differ.
- **Mirror availability varies.** Papacambridge covers CAIE well; xtremepapers covers Edexcel; AP free-response is on CollegeBoard; IB has no fully open mirror. If the mirror is paywalled or behind anti-bot protection, the skill stops and asks for PDFs.
- **Don't commit the PDFs.** Exam-board content is copyrighted. The `.gitignore` excludes `Papers/` and `*.pdf` by default — preserve that.
- **Frequency unit is the question.** A question with parts (a) and (b) on the same theme counts as ONE topic exposure. Some teachers prefer per-mark weighting; that's a different deliverable, easy enough to derive from the Questions sheet.
- **Topic taxonomy is opinion.** 15–25 buckets is the sweet spot, but reasonable people will disagree on whether to split *Tax incidence* from *Price controls*, etc. The skill picks an opinion and applies it consistently — trust or override.
- **Brand-new repo.** First public release. Issues + PRs welcome.

## Contributing

Areas where contributions land especially well:

- Parser regexes for other boards (Edexcel, AQA, OCR, IB, AP)
- Mirror discovery scripts for boards beyond CAIE
- Topic taxonomies for non-economics subjects (physics, chemistry, history, business)
- Per-mark-weighted frequency mode

## License

MIT — see [LICENSE](LICENSE).

---

Built with [Claude Code](https://claude.com/claude-code).
