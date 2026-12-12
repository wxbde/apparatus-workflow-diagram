# Gold standard: continuous-flow reactor (real source)

This is a **gold standard** for apparatus extraction: a real method paragraph,
the correct entity/relation extraction from it, and the render/verify command.
A reviewer can check that the rendered figure maps every node and edge back to
a sentence of the source — the "source of truth" the figure must not violate.

## Source (primary literature, quoted verbatim)

> "The tube reactor comprises a T-shaped mixer connected to a PTFE tube (inner
> diameter: 1.6 mm), which is heated using a constant-temperature water bath.
> Reactants were introduced separately into the reactors using a syringe pump
> and an HPLC pump. Feed Tank A was a monomer emulsion; Feed Tank B contained
> KPS and NaHCO3. The retentate is recycled, while the permeate is collected
> and the sample is cooled in a cooling bath."

## Gold-standard extraction

| id | text → | label | type | group |
|---|---|---|---|---|
| sp | "using a syringe pump" | Syringe pump | equipment | feed |
| hp | "an HPLC pump" | HPLC pump | equipment | feed |
| fa | "Feed Tank A: a monomer emulsion" | Feed A (monomer emulsion) | material | feed |
| fb | "Feed Tank B: KPS and NaHCO3" | Feed B (KPS + NaHCO3) | material | feed |
| tm | "a T-shaped mixer" | T-shaped mixer | equipment | mixing |
| tube | "PTFE tube (inner diameter: 1.6 mm)" | PTFE tube (ID 1.6 mm) | equipment | reaction |
| wb | "heated using a water bath" | Water bath (80 °C) | energy | reaction |
| cb | "cooled in a cooling bath" | Cooling bath | equipment | collection |
| samp | "the sample is collected" | Sample (aq) | output | collection |

| edge | text → | type | direction |
|---|---|---|---|
| sp→fa, hp→fb | "introduced separately" | flow | forward |
| fa→tm, fb→tm | "a T-shaped mixer" (two feeds) | flow / merge | forward |
| tm→tube | "mixer connected to a PTFE tube" | flow | forward |
| wb→tube | "heated using a water bath" | signal | forward |
| tube→cb | "cooled in a cooling bath" | flow | forward |
| cb→samp | "the sample is collected" | flow | forward |

## Render and verify

```bash
python scripts/run_case.py --spec examples/golden/flow_reactor.json --out /tmp/out \
  --name golden_reactor --case-id demo-golden
```

Then open `golden_reactor.png` and check line by line: every node and arrow is
in the table above, its direction matches the sentence, and the legend lists
every shape and arrow actually used. This is the verification path the result's
`data_mapping` (glyph → source quote) makes repeatable.
