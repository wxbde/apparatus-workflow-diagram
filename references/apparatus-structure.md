# Apparatus structure rules (装置结构表达)

Map a component list, assembly note, or method paragraph into nodes + edges.

## Entity types and their shapes

| wording in source | `type` | shape | when to use |
|---|---|---|---|
| reactor / pump / valve / column / tank / module / heater / exchanger | `equipment` | rounded rect | a self-contained process unit |
| sensor / chromatograph / spectrometer / balance / meter / gauge | `instrument` | rect | a measurement / detection device |
| joint / port / flange / fitting / seal / nozzle / inlet / outlet | `component` | circle | a small interface or connector |
| feed / reactant / solvent / intermediate / product / sample | `material` | ellipse | a substance that moves through the flow |
| waste / effluent / retentate / purge / tail gas | `waste` | ellipse (gray) | a discard stream |
| heat / power / steam / cooling water | `energy` | ellipse | an energy stream (not material) |

`component` is for SMALL interfaces with SHORT labels (e.g. "Port A", "Inlet").
A large part with a long name — a membrane, a column, a filter — is `equipment`
or `material`, not `component`; the circle shape is sized for a short tag.

## Relation types

- "connected to / attached to / mounted on / assembled with" → `connect` (no arrowhead).
- "flows into / fed to / pumped to / passes through / delivered to" → `flow` (arrow).
- "split into two streams / divided / branched into" → `split`.
- "combined / mixed / merged / joined" → `merge`.
- "recycled / returned / recirculated / refluxed" → `recycle` (dashed, usually backward).
- "discharged / vented / drained / purged" → `waste_out` (arrow to a `waste` node).

## Rules

- Keep the source's exact part ids and labels (P-101, R-2, V-3). Distinguish
  same-kind parts by `id`, never by renaming.
- Interface alignment: an edge must end at the node it physically attaches to;
  a dangling edge or a connection to the wrong node is an error.
- A stream that enters and leaves a unit goes in as `flow` (in) and out as
  `flow` (out); a closed loop is `recycle`.
- Do not invent ports or connections the material does not state; mark them
  `inferred` if you must assume a connection to make the drawing readable.
