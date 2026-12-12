# Apparatus / flowchart / roadmap verification checklist

Tick every item before finalizing. The programmatic self-check
(`run_selfcheck`) covers the machine-checkable items; the rest are human/LLM
judgement items — do them honestly.

## 1. Entities (components / materials / stages)

- [ ] Every node has a `type` (equipment/instrument/component/material/waste/energy/stage/milestone/method/target/input/output/decision/step).
- [ ] Part ids and labels match the source exactly (P-101, R-2, V-3); same-kind parts distinguished by `id`.
- [ ] Every node carries a `source` (file + quote) or explicit `inferred`.
- [ ] No invented component; no missing component the material states.

## 2. Relations (connections / flows / order)

- [ ] Every edge has a `type`, `direction`, and `source` (or `inferred`).
- [ ] "connected to" → connect (no arrow); "flows into" → flow (arrow); "recycled" → recycle (dashed); "vented" → waste_out.
- [ ] Step numbering matches text order (flowchart); stage order matches the roadmap.
- [ ] Both endpoints resolve to declared node ids (no dangling edges).

## 3. Direction and topology

- [ ] Material path reads source → destination; no reversed arrows.
- [ ] Split/merge/branch edges all recorded; loops return to an earlier step.
- [ ] Groups (zones/phases/stages) ordered left→right or by explicit x/y.

## 4. Legend and data encoding

- [ ] Legend lists every edge type and node shape actually used.
- [ ] Any color/size/width that encodes a value has a stated mapping with units.
- [ ] Numbers on the figure are in the glyph map with their source.

## 5. Editable source and export

- [ ] SVG delivered with text as `<text>` (editable, font replaceable).
- [ ] PDF delivered with embedded fonts; PNG at ≥300 dpi; both non-blank.
- [ ] Someone can change one label and re-export without redrawing.

## 6. Traceability and honesty

- [ ] `result.json` has case_id, status, inputs, figure_spec, outputs, data_mapping, sources, verification, changes, uncertainty, limitations.
- [ ] `status` is `partial` with each missing item named, if anything is absent.
- [ ] Conflicts between data and text are recorded, not silently resolved.

## Negative controls (must fail)

- An empty spec → `entities_present`, `relations_present` fail.
- An unknown entity type → `entity_types_valid` fails.
- A relation with a dangling endpoint → `relations_resolve_entities` fails.
- A relation without source → `relations_have_source` fails.
- A relation without direction → `relations_have_direction` fails.
- A blank PNG → `png_not_blank` fails (non-white pixel fraction ≈ 0).
- A blank PDF → `pdf_non_trivial` fails (≈1.2 KB, no `/F<number>` font reference).
- An SVG with no `<text>` → `svg_has_text` fails.
- An SVG with no entity label drawn → `entity_labels_in_svg` fails.
- A color/size-coded node with no legend mapping → `data_encoding_declared` fails.
- All entities the same type (flat list) → `entity_types_distinguished` warns.
- All relations the same kind → `relation_types_distinguished` warns.
- A flowchart step without a number → `steps_numbered` fails.
- A rendered bar height ≠ source value → `bar_heights_match_source` fails.
- A significance mark without a source/p-value → `significance_has_source` fails.

The real-evidence checks read back what was rendered (non-white pixel
fraction, PDF font reference, SVG `<text>` count, SVG label presence, rendered
bar heights vs source) instead of only checking that a file was written.
