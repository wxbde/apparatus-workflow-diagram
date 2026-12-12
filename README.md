# apparatus-workflow-diagram

A Skill for turning **experimental apparatus**, **process / workflow**, and
**research roadmap** material into semantically correct, source-traceable,
editable SVG/PDF/PNG figures.

## What it does

Reads a structured `spec` (extracted from the source material) and produces:

- an editable SVG (text kept as `<text>`),
- an embedded-font PDF,
- a high-DPI (300) PNG,
- a glyph map linking every node and edge back to its source quote,
- a `result.json` with status, checks, sources, versions, changes, uncertainty.

Three figure kinds (`figure_type`): `apparatus`, `flowchart`, `roadmap`, plus
`chart` (bar / line / scatter) from tabular data.

## Dependencies

Python 3 with `numpy` and `matplotlib` (both preinstalled). `openpyxl` or
`pandas` is optional and only needed to read `.xlsx`; CSV/TSV/JSON need nothing
extra. The library sets `matplotlib.use("Agg")` (headless-safe) and finds a CJK
font by name (Microsoft YaHei / PingFang SC / Noto Sans CJK SC / WenQuanYi …),
so Chinese labels render without tofu boxes.

## Usage

```bash
python scripts/run_case.py --spec spec.json --out /app/output --name figure1 --case-id CASE
```

See `SKILL.md` for the full workflow and the spec schema, and
`references/extraction-example.md` for a sentence-by-sentence walkthrough.

## Provenance and limits

- **Extraction** (text → spec) is LLM judgement guided by `references/*`; this
  Skill encodes the semantic grammar and validates consistency.
- **Quality/efficiency gains** are measured by the platform's base-agent vs
  skill-agent comparison; the `source`/`source_versions`/`tool_version` fields
  make that comparison reproducible.
- The fixed-case inputs are hidden and injected at evaluation time; the
  `examples/` are synthetic and labelled as such — they are not the formal
  answers.
- Does not perform data analysis, judge experimental design, or do journal
  layout.

## Files

| path | purpose |
|---|---|
| `SKILL.md` | the Skill entry point (name/description frontmatter + workflow) |
| `scripts/apparatuslib.py` | library: semantic tables, rendering, validation |
| `scripts/run_case.py` | one-command driver → `result.json` |
| `references/*` | apparatus / flow / roadmap / legend / extraction rules + failure list |
| `schemas/result.schema.md` | `result.json` contract |
| `checklists/verification.md` | checklist + negative controls |
| `templates/style_default.json`, `templates/rubric16.json` | reusable configs |
| `examples/` | synthetic examples + reusable test specs + gold standard |
| `RUBRIC_MAPPING.md` | scoring point → script/rule/check/evidence |
