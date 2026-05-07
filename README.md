# past-paper-topic-frequency

A Claude Code skill for building topic-frequency analyses of past exam papers.

Given a year window of past papers, the skill walks Claude through an end-to-end workflow that produces a clean Excel deliverable showing how often each topic recurs across years — useful for revision prioritisation.

Built from a real run on CAIE 9708 AS Paper 2 (Section B + C essays, 2021–2025, all variants), with every pitfall encountered baked into the workflow so future runs don't repeat them.

## What's in the box

| File | Purpose |
|---|---|
| `SKILL.md` | The skill itself — instructions Claude reads when invoked |
| `scripts/download_papers.sh` | Probe-then-sweep template for fetching PDFs from public mirrors |
| `scripts/parse_essays.py` | Robust parser, with the documented pitfall fixes |
| `scripts/build_xlsx.py` | Clean Excel builder with topic banding + heatmap |
| `examples/caie_9708_tags.py` | Reference shape for the populated tag dict |

## How to install (Claude Code)

Drop the repo into your skills directory:

```bash
git clone https://github.com/<you>/past-paper-topic-frequency.git \
  ~/.claude/skills/past-paper-topic-frequency
```

The skill will auto-load when Claude detects a relevant request — phrases like *"past paper analysis"*, *"topic frequency"*, *"which topics show up most"*, etc.

## What it does

1. **Clarifies scope** — exam board, level, papers, sections, years, deliverable shape.
2. **Probes one URL** before sweeping the rest — saves 30 wasted downloads if the pattern is wrong.
3. **Strips PDFs to relevant sections** before reading, to keep the token budget under control.
4. **Reads end-to-end in chronological order** so patterns emerge inductively.
5. **Builds a topic taxonomy** of 15–25 buckets, reconciled to the official syllabus.
6. **Tags every question** with primary + (optional) secondary topic.
7. **Outputs a clean Excel** — Coverage / Questions / Frequency by Year, with topic-grouped rows and a heatmap.

## Why a skill, not a script

The work is mostly in the *judgement* — sensible scope, reading the questions, settling on the right number of buckets, deciding what to drop from the deliverable. Those are LLM tasks. The scripts handle the boring bits (download, parse, render).

## Worked example

CAIE 9708 AS Paper 2 essays, 5 years × 2 sessions × 3 variants × Feb-March:
- 35 PDFs, 126 essay questions, 252 sub-parts
- Top recurring topics: Elasticity (13.5%), PPC & opportunity cost (11.1%), AD/AS / inflation (11.1%), Exchange rates & terms of trade (10.3%)
- Top-4 topics ≈ 46% of all essays.

## Adapting to a different exam

Edit:
- `scripts/download_papers.sh` — `BASE`, `SUBJECT_CODE`, `PAPER_NUM`, `YEARS`, `SESSIONS`, `VARIANTS`
- `scripts/parse_essays.py` — `PAPER_RE`, `SECTION_RE`, `QNUM_RE`, `PART_RE`, `MARK_RE`
- `scripts/build_xlsx.py` — `TOPIC_ORDER`, `TAGS`, `OUT_XLSX`, `SESSION_NAME`

The skill body in `SKILL.md` already documents the adaptation points.

## Notes on copyright

Scripts and methodology are MIT-licensed (below). **Do not commit the past-paper PDFs themselves** — exam-board content is copyrighted; the scripts download to a local directory you don't push.

## License

MIT
