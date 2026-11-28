---
name: xray-upstream-authoring
description: Shape an Xray implementation before or during coding using relevant human upstream precedents. Use for changes to ownership, native config and defaults, packet or stream behavior, or peer compatibility.
---

Use the [current direction](../xray-upstream-direction/SKILL.md) and the accepted scope before editing. The coordinator assigns the write set and resolves changes to the contract. Reopen a technical decision when a real caller, failed prediction or newer upstream evidence changes it. Evidence-only and read-only work stops at a recommendation.

When a historical precedent helps choose a mechanism, use the example that addresses the same caller or guarantee. For native ownership, context, or migration, inspect [RPRX's authored implementation and follow-ups](../xray-rprx-review/references/code-practice.md). For exact failure handling, framing, configuration combinations or cross-peer behavior, inspect [Fangliding's authored implementation and follow-ups](../xray-fangliding-review/references/code-practice.md). Use the [source rules](references/provenance.md) for attribution and adoption. Apply the part whose caller and guarantee match the current task.

- For a fix, name the changed branch and an input that distinguishes the repair from the failure. Preserve neighboring successful behavior.
- For a refactor, trace the responsibilities removed and show where used behavior is preserved. Re-run the old path as a comparison when byte, shutdown or API compatibility is at stake.
- For a new feature, trace the first real input to its consumer. When responsibility moves, identify which owner inherits each relevant duty, such as accounting or waking blocked I/O. For config, show an input, its built value and the observed consumer. For a wire change, identify what each supported peer sends and receives.
- For an optimization, preserve the affected behavior and identify the selected path, workload, metric and expected gain before changing the code. Route measurement and performance review through `xray-runtime-qualification`.

Carry the implementation decision and a discriminating check in the existing task record. Use [comparison](../xray-upstream-direction/references/compare.md) when a material choice remains. Keep validation evidence and preserve the agreed test scope. Hand the stable code or overlay and unresolved questions to the coordinator for the independent review required by the project routing.
