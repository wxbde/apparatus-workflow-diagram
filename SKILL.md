---
name: apparatus-workflow-diagram
description: Turn experimental-setup, process, and research-roadmap material (apparatus lists, assembly notes, protocol/method paragraphs, stage plans, source data) into semantically correct, source-traceable, editable SVG/PDF/PNG diagrams. Use when the task asks to draw, recreate, or edit an experimental apparatus / setup diagram, a process or workflow flowchart, or a technical roadmap; map components, equipment, instruments, materials, stages, milestones and their connections (connect, flow, split, merge, recycle, waste, sequence, branch, loop, dependency), keep flow direction and step order correct, add a consistent legend, or draw a data chart from tabular source data.
---

# Experimental apparatus / workflow / roadmap diagram Skill

One problem, solved end-to-end: **turn a setup / process / roadmap statement into
a diagram whose every component and every connection is correct, traceable to
its source, and editable.** These figures are claims, not decoration: each node
means a kind of object (equipment / instrument / component / material / stage /
milestone / step), each edge means a kind of connection or flow, and its arrow,
line style, direction, and position must match what the material says.

## Non-negotiable invariants

1. **Node kind → shape.** Equipment (rounded rect), instrument (rect), component
   (circle), material (ellipse), milestone (diamond), stage (rounded rect),
   step (rounded rect with number). Never draw every node as the same box.
2. **Edge kind → arrow/line.** A physical connection has no arrowhead; a
   material/energy/information flow has an arrow; recycle/loop and dependency
   are dashed; signal is dotted. An unstated relation is dashed and marked.
3. **Direction and order.** Flow follows the material path (left→right by
   default); step numbers follow the text order; stage order follows the
   roadmap. Reversed flow, dangling arrows, and renumbered steps are errors.
4. **Source or explicit "inferred".** Every node and edge carries a `source`
   (file + quote) OR `{"inferred": true, "reason": ...}`. Never invent a
   connection the material does not state.
5. **Legend = figure.** The legend is generated from the nodes/edges actually
   drawn; any color/line coding must be declared in `legend.data_encoding`.
6. **Editable + previews.** Deliver editable SVG (text as `<text>`) PLUS
   embedded-font PDF and high-DPI PNG. Someone can change one label and re-export.

## Where files live

- Input: `/input/case.json` and `/input/task.md`; source material (PDF/CSV/XLSX)
  is under `/input` or named by the case. Read the actual files.
- Work: `/app/work`. Output: `/app/output/result.json` + figures.
- Skill resources live under `/skills/weekly-skill/`: `scripts/apparatuslib.py`
  (library), `scripts/run_case.py` (driver), `references/*`, `schemas/`,
  `checklists/`, `templates/`.
- If `/skills/weekly-skill` is missing, apply the tables inline and write
  minimal matplotlib/SVG directly.

## Fast path (preferred — three steps)

1. Read `/input/case.json`, `task.md`, and the actual material. Take `case_id`
   from case.json and copy its `output_contract` (if any) into the spec so the
   result echoes every required field. Decide the figure kind from the material:
   an apparatus/equipment list → `apparatus`; a numbered procedure →
   `flowchart`; research stages/milestones → `roadmap`; tabular numbers →
   `chart`. Extract nodes (with `type` + `group`) and edges (with `type` +
   `direction` + `evidence`), each with a `source` quote. Write `spec.json`.

2. Render and verify in one command:

   ```bash
   python /skills/weekly-skill/scripts/run_case.py --spec spec.json --out /app/output --name figure1 --case-id CASE
   ```

   (Replace `CASE` with the `case_id` read in step 1; it is echoed into
   `result.json`.)

3. Read the printed verification. Any `fail` is a real defect (missing source,
   invalid type, dangling edge, blank preview) — fix the spec and re-run. The
   exact spec is saved as `figure1_spec.json` for verbatim re-runs.

This produces `figure1.svg` (editable) + `.pdf` + `.png` + `figure1_glyph_map.json`
+ `result.json` (case_id, status, six checkpoints, sources, verification, changes,
uncertainty).

## Workflow (step by step)

### Step 0 — Read, do not assume

Parse the actual PDF first (`pdf-text-tool` or `pdftotext`), then read the
extracted text — do not infer content from a file name or label. Record every
component, connection, step, and stage with its location. Do not fill gaps from
background knowledge; mark unstated links `inferred` with a reason.

### Step 1 — Choose the figure kind and write the spec

`figure_type` ∈ {`apparatus`, `flowchart`, `roadmap`}. Entity `type` ∈
{equipment, instrument, component, material, waste, energy, stage, milestone,
method, target, input, output, decision, step}. Relation `type` ∈ {connect,
flow, split, merge, recycle, waste_out, sequence, branch, loop, dependency,
signal, unknown}. `direction` ∈ {forward, backward, bidirectional}.

Groups: use `zones` (apparatus), `phases` (flowchart), or `stages` (roadmap) to
group nodes left→right; each entity may carry a `group` field. Explicit `x`/`y`
overrides the auto-layout for precise apparatus placement.

```json
{
  "figure_type": "apparatus",
  "title": "Membrane separation bench",
  "zones": ["feed", "membrane", "permeate"],
  "entities": [
    {"id": "pump", "label": "Feed pump", "type": "equipment", "group": "feed",
     "source": {"file": "methods.pdf", "quote": "feed pump P-101"}},
    {"id": "mem", "label": "Membrane module", "type": "equipment", "group": "membrane",
     "source": {"file": "methods.pdf", "quote": "hollow-fiber membrane module"}},
    {"id": "perm", "label": "Permeate", "type": "material", "group": "permeate",
     "source": {"file": "methods.pdf", "quote": "permeate collected"}}
  ],
  "relations": [
    {"id": "r1", "from": "pump", "to": "mem", "type": "flow", "direction": "forward",
     "source": {"file": "methods.pdf", "quote": "feed is pumped to the membrane module"}}
  ]
}
```

For a flowchart, use `type: "step"` nodes with `step_number`, and `sequence` /
`branch` / `loop` edges. For a roadmap, use `type: "stage"` nodes (one per
stage) plus `milestone` / `method` / `target` / `input` / `output` nodes, and
`dependency` / `sequence` edges.

### Step 2 — Check the semantics before rendering

- Component naming: keep the source's exact names and IDs (P-101, R-2); do not
  rename. Distinguish same-kind parts by id.
- Wording → relation: "连接到/由...连接" → connect; "流入/输送/进入" → flow;
  "分流/分为两路" → split; "汇合/合并" → merge; "回流/循环" → recycle;
  "排出/排放" → waste_out; "然后/随后" → sequence; "取决于/依赖" → dependency.
- Order: steps numbered 1..N exactly as the text; stages in chronological order.

### Step 3 — Render with the library

```python
import sys, json
sys.path.insert(0, "/skills/weekly-skill/scripts")
import apparatuslib as fl
spec = json.load(open("spec.json", encoding="utf-8"))
svg_path, glyphs = fl.render_figure(spec, "/app/output", "figure1")
checks = fl.run_selfcheck(spec, glyphs, svg_path, "/app/output", "figure1")
fl.write_glyph_map(glyphs, "/app/output/figure1_glyph_map.json")
```

For a data chart, use `fl.render_bar_chart` / `fl.render_line_chart`, or
`run_case.py` which dispatches on `chart_type` automatically. Chart data may be
a file (`data.path`, CSV/TSV/JSON/XLSX) **or inline** (`data.rows` = list of
dicts or list-of-lists with a header, or `data.values` = `{column: [..]}`).
Error bars: `error: {column, kind}`. Significance: a list of
`{between: [a, b], label: "*", p: 0.003}` (also accepts `pair`); the mark is
recorded in the glyph map with its p-value and source.

### Step 4 — Export and verify (real evidence)

`render_figure` saves `.svg` (text as `<text>`), `.pdf` (embedded fonts), `.png`
(300 dpi). `run_selfcheck` verifies: nodes/edges present and typed, every edge
has a direction and resolvable endpoints, every glyph has a source, edge
endpoint matches its type, no placeholders, SVG has editable text, PNG non-blank,
PDF non-trivial. Open the PNG and look at it; fix overlap or wrong arrow.

If the case ships its own rubric (e.g. a 16-point list), apply both it and the
machine checks, and record verdicts in `result.json` under `verification.rubric`
(one entry per point: item, verdict, evidence). `templates/rubric16.json` is a
ready skeleton.

### Step 5 — Write `result.json`

`run_case.py` writes it for you: `case_id`, `status`, `inputs`, `figure_spec`,
`outputs` (editable + previews with dimensions/dpi/color + glyph_map),
`data_mapping` (glyph→source), `sources`, `source_versions` (sha256),
`verification` (checks + summary + rubric), `checkpoints`, `tool_version`,
`changes`, `uncertainty`, `limitations`. A `partial` result must name every
missing item.

Read `/input/case.json` for its **`output_contract`** and copy it into the spec
(`"output_contract": {...}`); `run_case.py` echoes it and carries any required
field through, so the result matches the case's required schema. If the case
defines an output format or field not covered above, add it to the spec and it
is preserved verbatim.

### Step 6 — Source-preserving edit (change a label and re-export)

Edit the saved `<name>_spec.json` (the source of truth) and re-run — do not
hand-edit the PNG:

```bash
python /skills/weekly-skill/scripts/run_case.py --spec OUT/figure1_spec.json --out OUT --name figure1 --case-id SAME_CASE_ID
```

Verify: new label in the SVG `<text>`, old label gone, glyph count unchanged,
`changes` records the edit.

## Error handling

- **Missing flow direction**: draw dashed and mark `unknown`; never guess an
  arrowhead.
- **Same-name parts**: disambiguate by `id` (P-101 vs P-102); keep the source's
  spelling.
- **Data contradicts text**: keep the material's numbers, record the conflict in
  `uncertainty`/`limitations`.
- **Interface / connection conflict**: if the material gives two incompatible
  statements about one joint or stream (e.g. "A connects to B" but the figure
  caption says A → C), do not silently pick one. Draw the text-stated relation,
  mark the conflicting one `inferred`/`uncertain`, and record both in
  `uncertainty` with the two quotes.
- **Missing CJK font**: `find_cjk_font()` falls back automatically.
- **Export fails / renderer missing**: `status` becomes `partial`; `limitations`
  names the missing preview; the editable SVG is always delivered.
- **Canvas overflow / overcrowded**: reduce nodes or set explicit `x`/`y`; re-open
  the PNG to confirm readability.

## Bundled resources

- `scripts/apparatuslib.py` — `render_figure`, `render_bar_chart`,
  `render_line_chart`, `validate_figure`, `validate_chart`,
  `verify_rendered_outputs`, `run_selfcheck`, `find_cjk_font`,
  `write_glyph_map`, `write_result`, `load_table` (CSV/TSV/JSON/XLSX).
- `scripts/run_case.py` — one-command driver.
- `references/apparatus-structure.md` — component/interface/assembly rules.
- `references/flow-sequence.md` — step order, branch/loop, material flow rules.
- `references/roadmap-stages.md` — stage/milestone/dependency rules.
- `references/legend-coding.md` — color/line/size → data mapping rules.
- `references/extraction-example.md` — sentence-by-sentence text→spec walkthrough.
- `schemas/result.schema.md` — the `result.json` contract.
- `checklists/verification.md` — the annotation checklist + negative controls.
- `templates/style_default.json`, `templates/rubric16.json`.
- `RUBRIC_MAPPING.md` — scoring point → script/rule/check/evidence.
- `README.md` — dependencies, provenance, limits.
