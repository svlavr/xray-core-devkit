---
name: xray-feature-delivery
description: Implement and verify an authorized Xray capability through its real consumer. Use for new or changed behavior from selected mechanism to stable integrated review.
---

# Deliver the consumer outcome

Carry the scoped Xray design decision from intake to the first real consumer and the integrated review. If the chosen owner or retained compatibility changes, revisit the direction with the coordinator.

Identify the authorized target, real entry point, consumer-visible outcome,
retained guarantees, and a check that would reject an incomplete change. Keep
evidence and scope decisions in the existing task record. An accepted direct
fix can move into implementation. If viable mechanisms differ in responsibility
or behavior, use practical solution research or design exploration to settle the
actual difference. Main selects ready independent lanes by concrete outputs
and assigns disjoint paths or isolated worktrees to writers.

Work in executable slices from input through production wiring to output.
Choose any wrapper, fallback, retry or abstraction for a demonstrable consumer
requirement or failure. Follow the bounds the change affects through errors,
cancellation, ownership, buffering and cleanup. Reuse a working native
mechanism where its contract meets the need.

Example: if a SOCKS change adds an outbound option, drive `Server.Process`
from the configured inbound and check the chosen outbound receives the
expected destination and payload. Include an omitted-option control. A patch
can build and pass decoder tests while the process still sends the old
destination. Inspect the return and cleanup when that outbound fails.

Select protocol qualification for config-to-wire, routing, framing or peer
changes, and the one relevant runtime qualification method for concurrency,
trust, target/ABI or measured cost. For a material unresolved behavior use
a bounded deciding experiment. Main sends stable nontrivial changes to an
independent reviewer. For substantive shared Xray changes, use an
author-derived reviewer when the upstream question adds a distinct finding.
Use simplicity review when a plausible layer removal preserves the complete
outcome. A narrow change need not load unrelated review methods.

Before promoting an experiment, trace the real candidate for each material
promise. For example, a configuration change might use a new resolver only for
explicit settings while the default path still uses the former one. Show the
selecting condition and the outcome for both inputs. If the task promised one
resolver for both, keep the migration open. An approved compatibility fallback
can remain when its scope and behavior are visible. Use a source trace for a
structural claim and an observable control for the behavior it must preserve.

Repair confirmed findings and recheck affected integrated bytes. Verify the
behavior the caller receives and the relevant failure case. Report required
outcomes that remain blocked, source and artifact identities, scope decisions,
actual checks and their limits. Apply the project's publication route for the
selected target only within its explicit authority.

Use the upstream PR route for public contributions and the owner-selected
implementation/checkpoint route for a fork. Follow the supplied repository
and ref authority when publishing.
