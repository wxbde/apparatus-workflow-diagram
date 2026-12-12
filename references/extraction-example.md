# Sentence-by-sentence text → spec walkthrough

Source (synthetic method paragraph, for illustration only):

> "The feed solution (S-1) is pumped by P-101 through a 0.22 µm filter into the
> hollow-fibre membrane module M-101. The retentate is recycled to the feed tank,
> while the permeate is collected and the remaining gas is vented. Samples are
> analysed by HPLC every 30 min; if the purity is below 95 %, the run is
> repeated."

## Step 1 — entities (each with a `type`, `group`, `source`)

| text | id | label | type | group |
|---|---|---|---|---|
| feed solution (S-1) | s1 | Feed solution S-1 | material | feed |
| P-101 (pump) | p101 | P-101 | equipment | feed |
| 0.22 µm filter | f1 | Filter 0.22 µm | equipment | feed |
| hollow-fibre membrane module M-101 | m101 | M-101 | equipment | membrane |
| retentate | ret | Retentate | material | membrane |
| permeate | perm | Permeate | material | permeate |
| gas | gas | Vent gas | waste | permeate |
| HPLC | hplc | HPLC | instrument | analysis |
| purity < 95 % (decision) | d1 | Purity ≥ 95 %? | decision | analysis |

## Step 2 — relations

| sentence | from → to | type | direction |
|---|---|---|---|
| "pumped by P-101 … into … M-101" | p101 → m101 | flow | forward |
| "through a filter" | f1 (on the path) | connect | forward |
| "retentate is recycled to the feed tank" | m101 → s1 | recycle | backward |
| "permeate is collected" | m101 → perm | flow | forward |
| "gas is vented" | m101 → gas | waste_out | forward |
| "analysed by HPLC" | m101 → hplc | signal | forward |
| "if purity below 95 %, the run is repeated" | d1 → p101 | loop | backward |

## Step 3 — what to mark inferred

- The filter sits "through" the path but the text does not give its exact port;
  mark the filter→module edge `{"inferred": true, "reason": "in-line filter"}`.
- The HPLC reads the permeate, not the module: use `signal` from `perm` (or
  `m101`) only if the text says which stream; otherwise `inferred`.

Every node/edge keeps its `source` quote from the paragraph, so a reviewer can
read the sentence and check the diagram line by line.
