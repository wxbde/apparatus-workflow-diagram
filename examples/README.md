# Examples (synthetic — labelled as such)

These are **synthetic examples** for exercising the Skill; they are NOT the
hidden fixed cases and NOT the formal answers.

Minimal apparatus example:

```bash
python scripts/run_case.py --spec examples/cases/membrane_bench.json --out /tmp/out --name membrane --case-id demo-membrane
```

## Reusable test specs (题集)

| spec | covers |
|---|---|
| `membrane_bench.json` | apparatus: equipment/material/waste + flow/recycle across zones |
| `sample_prep_flow.json` | flowchart: numbered steps + decision + branch + loop |
| `research_roadmap.json` | roadmap: stages + milestones + sequence/dependency |

## Gold standard (金标准)

`golden/flow_reactor_golden.md` is a real primary-literature method paragraph
with its gold-standard extraction (every node/edge → source quote) and the
render/verify command. Use it to check that the figure maps to the source line
by line — the same path `result.json`'s `data_mapping` makes repeatable.
