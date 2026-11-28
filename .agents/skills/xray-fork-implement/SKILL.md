---
name: xray-fork-implement
description: Implement or fix an approved bounded Xray Core code, configuration, test, contract, documentation, CI or plan slice, validate and independently review it, then apply the human's explicit checkpoint policy. Use for direct implementation requests and accepted plans, not read-only research or unresolved architecture choices.
---

# Deliver the authorized slice

Start from verified source, accepted task, caller, write scope and dirty
overlap. Capture the old behavior or evidence where it affects acceptance.
For example, a writer loses cancellation during a buffered send. Trace the
blocking call and who owns wakeup. Change that owner within scope, then use an
existing regression check or a focused test to show a blocked send returns on
cancel while a healthy send still delivers bytes. Include shutdown ownership
when state can survive failure or retry. A failed claim goes to the smallest
check that distinguishes it from the surrounding behavior.

For shared/exported Go or removal, use compiler-aware analysis first. Select
upstream design and authoring guidance from CODEX_PACK for changed shared
native behavior. Map only implicated config/wire/peer, lifecycle, trust, ABI
or performance boundaries. Measure quantitative performance claims. Preserve
applicable native errors, cancellation, custody, packet destinations, batching,
byte meaning and honest partial/unknown outcomes. Preserve explicit source-owner policy and selected user/control/measurement boundaries.

Use `xray-feature-delivery` for a capability and narrow source or test probes for
uncertain mechanisms. Revisit a design or scoped requirement on evidence and
record the change. Preserve all accepted outcomes still in scope through their
actual consumer. For tooling changes exercise the changed launch and result.
Use workflow evaluation if the claim is comparative or disputed.

Follow CODEX_PACK for isolated writers and stable independent review. Native
children never change Git. Authorized external writers return exact local SHA,
owned paths and checks from the prepared worktree/queue. Main integrates,
retains unrelated dirty/staged work, and verifies the combined bytes through
the affected caller. Reuse a matching executed check or review. Preserve
original tests and actual fixture outcomes under the project's policy. Android
qualification applies to a real accepted artifact/device boundary.

Use the source-owner policy under docs/WORKFLOW.md for explicit checkpoint authority. If accounting applies, report exact files/per-file lengths and added/deleted/net by category against the adopted baseline and catalog. Keep skips and failures explicit. No commit, push, CI, release or artifact upload follows from the distribution itself.
