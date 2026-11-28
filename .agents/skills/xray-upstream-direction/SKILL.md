---
name: xray-upstream-direction
description: Establish the design direction for a substantive change to Xray runtime, config, protocols, APIs or architecture using the current caller and relevant upstream evidence.
---

1. Record the task's authorized outcome, the relevant shipped behavior at the pinned revision, and any applicable public decision. State these separately. Identify the owner replacing or retaining each obligation. Give a concrete observation that would change the choice.
2. Walk one actual request, config value, stream or datagram through the relevant caller. Locate any data-path relay, lifetime boundary, or API/peer promise the option changes. Compare a second viable mechanism only when it could improve the outcome or uncover a missed constraint. Use [the comparison guide](references/compare.md) for a real unresolved alternative or PR split.
3. An implementation can change an existing mechanism when the intended behavior and tests support it. A shared carrier can justify a buffer for sibling progress. Setup-time registration or a serialization format may fulfill a used extension or interop contract. Architectural proposals can identify a missing owner or unsupported lifecycle transition without selecting a new context type, removal of every queue, or a blanket protobuf migration. Decide from the affected caller. For a material behavior change obtain independent functional review on the same source and test boundary.

## Worked example: route ownership and a UDP destination

Check `transport/internet/udp/dispatcher.go` and the affected proxy's UDP loop. Distinguish the first destination used to admit a route, the destination carried on subsequent packets, and the lifetime of the association. A design that passes native endpoints into `DispatchLink` can replace the relay while preserving the first-route rule. A design that looks up a route for each destination changes selection. Send A, B, A through one association while the first route stays live. Compare the distinct configured route tags and delivered packet destinations. Test expiry or replacement separately, where reopening can change the route. A new control API or carrier lifetime redesign belongs with this change only if the selected consumer needs it. [RPRX's migration scope](https://github.com/XTLS/Xray-core/pull/7364#issuecomment-7147386144). [Connection ownership discussion](https://github.com/XTLS/Xray-core/pull/7364#issuecomment-7191908452)

## Target a historical question

Start with the shipped code and any supplied decision. Name the missing fact before looking up history, for example whether the reviewer requested per-packet routes in the migration PR. Search the matching part of [evolution](references/evolution.md) or search for the relevant local excerpts. Run the following from the tooling checkout. Refresh the single public thread when current state, attribution or edited language changes the recommendation.

~~~text
python -B .agents/skills/xray-upstream-direction/scripts/search_history.py search --repo Xray-core --number 7364 --author RPRX --limit 3 DispatchLink
python -B .agents/skills/xray-upstream-direction/scripts/refresh_thread.py https://github.com/XTLS/Xray-core/pull/7364
~~~

On a cache miss choose the specific public permalink that can answer the question. Check its author, date, scope, shipped change and relevant follow-up. Where only an open proposal exists, record it as such. Keep private inputs out of public searches. [Cache and coverage](references/source-inventory.md).
