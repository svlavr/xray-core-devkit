---
name: security-threat-model
description: Model the trust boundaries and defensive controls of an explicitly requested Xray Core path. Use for scoped threat modeling with repository evidence and deployment assumptions.
---

# Model the selected trust boundary

Pin the checkout/ref and define the deployment, reachable inputs, assets and
root-to-sink path under the assigned scope. Distinguish upstream behavior, fork
changes, platform/binding behavior, CI/artifact provenance and downstream
consumers where they actually cross the trust boundary.

For each material risk describe the entry point, actor privilege, intended
restriction, reachable sink and consequence under stated deployment assumptions.
Record the existing guard and evidence, defensive change if needed, a safe
negative control and residual risk. Rank likelihood and impact only with a
stated exposure assumption. Prefer a few source-backed risks over category
coverage. Redact secret values and leave concrete exploit development outside
the report.

Example: if the deployment restricts handler management to operators, follow
the configured API ingress to `handlerServer.RemoveOutbound` in
`app/proxyman/command/command.go`. Use a disposable test config to verify an
unauthorized management request is rejected with the handler registry intact.
Verify the intended operator path with `ListOutbounds`.
A successful local request alone establishes request handling on that path,
while deployment exposure and isolation need separate evidence.

Ask about deployment, privileges or data only when the answer can change the
ranking or a material conclusion. Draw a small data-flow diagram if it makes
an interaction clearer. Deliver the report in the requested format and save it
only at an authorized location. Use [report sections](references/output-contract.md)
when the task calls for a written deliverable.
