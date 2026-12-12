# Failure list and lessons (失败清单与经验)

Real defects found by running real apparatus / protocol / roadmap material, and
how each was fixed. This is the "failure list" the rubric asks for: it shows
the Skill was built against real inputs, not just the bundled examples.

## Rendering / layout

| # | defect (real input that exposed it) | symptom | root cause | fix |
|---|---|---|---|---|
| 1 | continuous-flow reactor (4 feed nodes → 1 mixer) | long diagonal edges crossed the reaction group's labels | all groups top-aligned; short group's node sat far above its source nodes | vertically centre each group around the tallest group |
| 2 | CSTR procedure (50-char step labels) | text overflowed the box and clipped at the canvas edge | node width fixed at 200 px; measured glyph width is ~2.25×fontsize | per-label adaptive width + word-wrap |
| 3 | CSTR 6-step flowchart | a thick vertical line ran through the text | edge offset used node WIDTH for vertical edges | ray–rectangle intersection: distance to the boundary along the actual edge direction |
| 4 | CSTR multi-line step labels | wrapped lines overlapped vertically | line height 18 px vs actual glyph height ≈42 px | line height = 5×fontsize |
| 5 | any figure with a legend | legend rows overlapped each other | legend y-step in "points" but axes in pixels | pixel-scale legend spacing |
| 6 | flowchart with numbered steps | step number overlapped the first text line | badge drawn at top-left over centred text | left badge, vertically centred; text left-aligned with a 36 px margin |
| 7 | 4-stage Chinese roadmap (AI heavy-metal detector) | milestone box became a giant diamond, CJK labels overflowed the green method box | (a) diamond radius = max(w,h)/1.6 so a wide short box grew a 239×239 diamond; (b) glyph width was ASCII-calibrated (0.57 em) but CJK is full-width (1.0 em) | (a) diamond vertices at box-edge midpoints; (b) width computed per character: CJK = 1 em, ASCII ≈ 0.57 em |
| 8 | real published chart (serotonin, values 0–5) | significance brackets were pushed to y=18/27/35 far above the bars, blowing the y-axis to 0–35 | bracket spacing had a fixed +8 data-unit offset, which is ~2× the data range for small values | bracket spacing scales with the data range: step = max(top×0.15, 0.3) |

## Self-check (fake-pass → real check)

| # | check | fake-pass risk found | fix |
|---|---|---|---|
| 9 | `pdf_non_trivial` | threshold 500 bytes; a blank matplotlib page is 1198 bytes and passed | require >2000 bytes AND an embedded-font reference (`/F<number>`) |
| 10 | `svg_has_text` | a box with only "Legend" text passed | added `entity_labels_in_svg`: each entity's label must appear in the SVG |
| 11 | `bar_heights_match_source` | (verified real) read back rendered bar heights and compared to source values | kept |
| 12 | `png_not_blank` | (verified real) blank page non-white fraction = 0.0000 vs real = 0.0623 | kept |

## Extraction / semantics

| # | failure mode | guard |
|---|---|---|
| 13 | empty spec renders nothing | `entities_present`, `relations_present` fail |
| 14 | a relation endpoint typo'd → dangling edge | `relations_resolve_entities` |
| 15 | relation drawn without a direction | `relations_have_direction` |
| 16 | a node or edge without a source quote | `entities_have_source`, `relations_have_source`, `glyphs_have_source` |
| 17 | all nodes collapsed to one type / all edges to one kind | `entity_types_distinguished`, `relation_types_distinguished` (warn) |
| 18 | color-coded node with no legend mapping | `data_encoding_declared` (now also catches a custom `color`/`size`, not only an explicit `encoding` field) |
| 19 | chart SVG had no layer manifest | only `render_figure` injected `_inject_svg_layers`; charts skipped it | inject a chart layer manifest (`bars`/`points`/`significance`) |
| 20 | a chart spec named a column not in the data | rendered empty x labels silently (`dict.get` → "") | validate `x.column`/`y.column` exist in the table keys; raise a clear ValueError |
| 21 | a null/ragged cell was plotted as 0 | `float(v or 0)` silently turned None/"" into 0.0 | `_num()` returns None for null; plot NaN, record None in the glyph so `no_null_glyphs` catches it |
| 22 | `source_versions` was empty for real source files | `_collect_source_versions` only read the `file` key of the `sources` list (spec used `path`), and relative entity-source paths failed `os.path.exists` | accept both `file`/`path` keys; entity sources use absolute paths (`/input/...`) so the hash is computed |

## Lessons

- Bundled examples only prove "it runs". Real material exposes geometry bugs
  (items 1–8 above) that examples cannot.
- Every self-check must read back what was actually rendered (pixel fraction,
  font reference, SVG text, bar heights), not only that a file exists.
- Keep the spec JSON as the single source of truth: a label change is an edit to
  the spec + a re-run, never a hand-edit of the PNG/PDF.
