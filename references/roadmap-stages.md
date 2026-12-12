# Technical roadmap rules (技术路线表达)

Turn a research plan into stages + milestones + methods + inputs/outputs, with
dependencies that show a推进 order, not a flat list.

## Node types

| role | `type` | shape |
|---|---|---|
| a phase of the plan (阶段) | `stage` | rounded rect |
| a checkable deliverable / checkpoint (里程碑) | `milestone` | diamond |
| a technique / approach used (方法手段) | `method` | rect |
| the goal / outcome of a stage (目标) | `target` | ellipse |
| what a stage consumes / produces (输入输出) | `input` / `output` | parallelogram |

## Relation types

- "stage A precedes stage B / 然后进入下一阶段" → `sequence` (solid arrow).
- "stage B depends on stage A / 依赖 / 前提" → `dependency` (dashed arrow).
- A milestone is reached BY its stage: use `sequence` (stage → milestone), or
  place the milestone inside the stage group.

## Rules

- Stages are listed in chronological order in `stages`; nodes are grouped with
  `group: "<stage name>"`. The layout places stage groups left→right.
- Every stage should have at least a `target` or `milestone` if the material
  states one; a stage with neither should be marked in `limitations`.
- A dependency must point BACKWARD in time (later → earlier) or FORWARD as a
  "feeds into" if the material says so; do not draw a later→earlier `sequence`.
- Do not collapse parallel stages into one; each distinct stage is its own node.
