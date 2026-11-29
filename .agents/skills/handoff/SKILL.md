---
name: handoff
description: Create a compact Xray Core continuation note from current files, diffs, exact baseline and validation evidence when asked to continue elsewhere or hand work over. Do not use instead of completing the current authorized slice.
---

# Hand off a bounded next action

Write a continuation note only when requested. Record the objective, exact
source cwd, branch/HEAD and adopted official pin, toolkit revision, authorized
write scope and overlapping dirty paths. Link current contracts and receipts.
Give the produced artifact or checkpoint, checks actually executed, open
required outcomes, dependency/blocker and next action with its owner. Include
remote/ref authority when the next action depends on Git.

Example: “Reviewed local SHA <sha> on <branch>. Reference lookup and host test
passed from that tree. The Android artifact has no device result. Pending:
load <artifact hash> through the named consumer on the specified AVD.”
Use the observed result instead of copying this example's outcome.

Carry forward the latest approved design and any rejected or experiment-only
options that still affect the candidate. Start with a surviving old mechanism,
new path selection or changed guarantee when it qualifies the reported outcome.
Name its location and scope so the next owner can act on it.

A completed slice and the enclosing task can have different status. Carry
remaining accepted outcomes and scope decisions. Distinguish private commit,
filtered public SHA, and deployment pin. An older task note supplies evidence;
current scope and the selected source's instructions determine authority. Complete a still
possible authorized slice before handing off. Source/host checks describe
their real boundary and leave unsupported device, network, performance and
release results explicit.
