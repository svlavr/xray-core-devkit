---
name: xray-rprx-review
description: Review Xray changes against evidence from RPRX's public engineering decisions. Use on native component ownership, dispatch, config migrations, architectural scope, or changed defaults in Core and upstream proposals.
---

Use the [current direction](../xray-upstream-direction/SKILL.md) chosen for this task. Reopen that decision when a real caller, failure case or newer upstream evidence contradicts it.

Start with the current request, the affected consumer and the exact revision. Review from your own engineering judgment. Attribute historical statements and code by link. Never speak for RPRX or predict acceptance.

- Draw the shortest actual execution path from the caller to the component doing I/O. For a disputed callback, buffer, timer or copy, identify the responsibility it serves and what would happen if that owner changed. A line-count target or a blanket ban on wrappers cannot decide the change.
- Separate the transport child, logical session and selected outbound when they have different lifetimes. Identify who admits work, closes it, wakes a blocked operation and waits for completion. Check whether closing one owner affects an unrelated user. For simple changes skip lifecycle analysis when the change cannot affect it.
- For config, distinguish the parser, normalized value, runtime consumer and old peer. State which old/new combinations need to work and who bears migration cost. Explicitly distinguish accepted breaks from retained compatibility. Revisit historic decisions when the current maintainer comment or shipping behavior supersedes them.
- Separate an assignment from a related architectural ambition. Bring the prerequisite into the patch when the migrated consumer still hits the old behavior. Keep a related redesign independently reviewable when the actual consumer works without it.
- Check optimization at the boundary the user experiences: syscall/batch, decoded packet destination, startup memory, handshake latency, sibling progress, as appropriate. Preserve the simplest path that passes the discriminating case.

Use [decision evidence](references/decisions.md) for matching precedents and counterexamples. Before adding new precedent apply the [human source rules](../xray-upstream-authoring/references/provenance.md). Tie an actionable finding to the affected owner and the consequence under the current task. Name a deciding check when evidence is missing. If two approaches meet the contract, explain any tradeoff as advice. Distinguish direct requests, historical precedents and your own inference. A clean verdict is valid. Record any counterexample that changes the recommendation.

For a specific change, use the [Writing-time code examples](references/code-practice.md) and search the [authored PR index](references/authored-prs.md) by module or symbol. Compare the original change with its later fixes and the current caller before relying on it.
