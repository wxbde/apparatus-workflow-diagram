# Step order and material-flow rules (步骤顺序 + 材料流向)

Turn a procedure / protocol paragraph into a numbered flowchart, and keep
material / energy / information flow directionally correct.

## Step numbering

- Every `type: "step"` node has a `step_number` 1..N that matches the text
  order. Renumbering is a defect; the check `steps_numbered` verifies it.
- The main sequence is the backbone (`sequence` edges, solid arrows).
- A decision node (`type: "decision"`) branches with `branch` edges; a return
  path to an earlier step is `loop` (dashed, backward).
- A parallel branch is a `branch` edge, not a new `sequence` edge.

## Flow direction (material / energy / information)

| wording | relation | endpoint | linestyle |
|---|---|---|---|
| "then / next / subsequently / afterwards" | `sequence` | arrow | solid |
| "if yes / if no / otherwise / depending on" | `branch` | arrow | solid |
| "repeat / go back to / recirculate" | `loop` | arrow | dashed |
| "send / transfer / convey to" | `flow` | arrow | solid |
| "read / measure / signal to" | `signal` | arrow | dotted |

## Rules

- No reversed arrows: a stream must point from source to destination as stated.
- No dangling edges: every edge's two ends resolve to declared nodes.
- Split/merge: two outgoing `branch`/`split` edges from one node, or two
  incoming `merge` edges, must both be recorded — do not collapse a branch into
  a single line.
- A loop must return to an EARLIER step; a "loop" to a later step is a
  direction error.
