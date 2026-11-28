---
name: xray-design-exploration
description: Compare and independently challenge complete Xray designs when a technical decision remains open. Use source evidence or a deciding experiment before selecting a mechanism.
---

# Compare complete mechanisms

State the requested behavior, its real caller, retained guarantees and the
decision that still matters. Include current behavior if viable. For each
serious alternative identify which owner accepts, produces and finishes the
work, what changes in failure or cancellation, and the concrete fact that
would make the option unsuitable. An authorized direct repair can follow its
normal validation when existing evidence already decides the mechanism.

Example: replacing a dispatch relay with a direct `transport.Link` may
remove independent copy loops. Compare the old pipe pair and the direct
caller-owned endpoints. Trace which owner releases buffers after a downstream
failure and how a blocked writer wakes. Test a successful transfer and a
controlled stop on the same real ingress before selecting on fewer copies.

Main uses ready independent questions to choose existing roles. An explorer
or researcher establishes source facts, `mu_innovator` develops complete
options, and `mu_design_critic` tests actual assumptions or proposes a supported
alternative. Preserve competing initial proposals before exchanging criticism
when independence matters. Use the selected workflow's source/delivery
guidance for relevant upstream facts, and bring in `mu_test_architect` only
when the observation itself needs independent design. Use
`xray-decision-experiment` when existing evidence leaves a deciding uncertainty.

Give the implementer the chosen consumer path, rejected alternatives and reasons,
the deciding evidence and any unresolved deployment or authority choice.
Technical assumptions may be revised on evidence. Main owns integration and
material human scope decisions. Dissent, zero findings and retaining the
existing mechanism are valid outcomes. Continue accepted implementation
through integrated consumer verification.
