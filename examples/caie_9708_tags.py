"""Reference: populated TOPIC_ORDER and TAGS for CAIE 9708 AS Paper 2 essays.

This is what a fully-tagged tag dict looks like after Phase 6 (taxonomy +
tagging) of the past-paper-topic-frequency workflow. Use it as a shape
reference when tagging a new exam — copy it into scripts/build_xlsx.py and
replace the contents.

Key conventions:
  - TOPIC_ORDER is the controlled vocabulary, in syllabus flow order.
  - TAGS maps (paper_id, q_num) → (primary_topic, secondary_topic_or_None).
  - Every paper_id matches what parse_essays.py emits (e.g. "9708_s24_qp_22").
  - Q-numbers vary by syllabus: 2/3/4 (old) and 2/3/4/5 (new).
  - When a question genuinely spans two topics, set secondary; otherwise None.
  - The frequency table counts ONLY primary; secondary is recorded but not
    counted, to avoid overlapping percentages.
"""

TOPIC_ORDER = [
    # Microeconomics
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
    # Macroeconomics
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

TAGS: dict[tuple[str, int], tuple[str, str | None]] = {
    # ---- 2021 (old syllabus, Section B only, 3 essays/paper) ----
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

    ("9708_w21_qp_22", 2): ("PPC & opportunity cost", "International trade & protectionism"),
    ("9708_w21_qp_22", 3): ("Tax incidence & indirect taxes", "Price controls & subsidies"),
    ("9708_w21_qp_22", 4): ("AD/AS, inflation & deflation", None),

    ("9708_w21_qp_23", 2): ("Economic systems", "Public, private & free goods"),
    ("9708_w21_qp_23", 3): ("Elasticity", None),
    ("9708_w21_qp_23", 4): ("AD/AS, inflation & deflation", "Monetary policy"),

    ("9708_m21_qp_22", 2): ("PPC & opportunity cost", "Supply-side policy"),
    ("9708_m21_qp_22", 3): ("Elasticity", "International trade & protectionism"),
    ("9708_m21_qp_22", 4): ("Demand, supply & market equilibrium", "Price controls & subsidies"),

    # (... 2022, 2023, 2024, 2025 entries continue in the same shape ...)
    # The full populated set lives in the working repo; this file shows the
    # structure and a representative slice. Copy this format and tag every
    # (paper_id, q_num) you parse.
}
