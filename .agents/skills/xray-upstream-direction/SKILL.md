---
name: xray-upstream-direction
description: Establish the design direction for a substantive change to Xray runtime, config, protocols, APIs or architecture using the current caller and relevant upstream evidence.
---

# Xray Core design direction

Main applies this skill when framing a Core task, before picking an implementation, and again when the final diff changes the choice. It covers new capabilities, maintenance, removals, optimizations, public PRs and an owner's fork. Go Xray-core serves multiple protocols. RPRX described simplifying unused mechanisms while preserving the configuration of supported features. Check that historical direction against today's users and the accepted task. [Multiprotocol scope and compatibility](https://github.com/XTLS/Xray-core/issues/1963#issuecomment-1514814850)

Start with the consumer and the intended result. Select only the architectural questions the change raises.

- **Who owns the behavior?** Trace a request, value, packet or build artifact from entry to use. Prefer a call chain whose construction, dependencies and responsibilities can be followed in source. If callbacks, registration or configuration conversion obscure it, identify what caller can now own that work directly. At construction, identify required and optional dependencies and where setup errors surface. At a format boundary, keep conversion with the consumer that needs it. Preserve a used extension point, wire representation or external API until the task provides a migration.
- **What makes the existing mechanism legacy here?** Name the obsolete job, the reachable old path and the replacement owner. Follow setup, normal traffic and teardown in the candidate. When removing a relay is a task requirement, moving its pipes, copy loops or queues behind another adapter fails that requirement. A retained buffer serving backpressure, framing or vector I/O has a different obligation: verify the need and lifetime. Account for each supported capability before deleting it. Name the next improvement an intentional compatibility break enables and how affected consumers migrate. [Architecture discussion](https://github.com/XTLS/Xray-core/pull/7364#issuecomment-7190558980) · [Finalmask deletion review](https://github.com/XTLS/Xray-core/pull/7357#issuecomment-7242824800)
- **Where does lifetime end?** Identify who starts and stops admission, cancels pending work, wakes blocked I/O, and observes completion. Keep child, user, handler and instance lifetimes distinct wherever shared state exists. If identity or authorization crosses the boundary, trace which verified input may change another user's state, routes or counters. Verify closing one owner leaves its independent neighbor usable. [Transport-child and shutdown discussion](https://github.com/XTLS/Xray-core/pull/7364#issuecomment-7191908452)
- **What proves the change through its real consumer?** For DNS or configuration, follow omitted, explicit and deprecated values through parsing, normalization and effective lookup or routing. For a protocol or API, exercise promised old/new peers or external implementations. For a build or ABI change, load the artifact through a relevant consumer on the claimed target. For an optimization, compare the same delivered workload, including a fallback case. For a new feature show the first input, owning component and observable result, plus the existing behavior when disabled.

Keep the design decision short: current contract, what the new owner provides, which old execution disappears or remains justified, and what observation would overturn the decision. Distinguish the user's current assignment, shipped behavior at the source revision and maintainers' future proposals. For a genuine design tradeoff use [comparison](references/compare.md). The writer uses the decision at the changed seam. Independent review traces it in the actual diff, including relocated work and any lost capability.

## Applying the direction

- **Transport composition.** RPRX proposed bringing dial/hub paths through Finalmask while preserving the custom dialer. A separate cleanup would have lost Vision's ability to see through a wrapper. That PR closed unmerged. For a future change, check both paths, the custom dialer and the wrapper's real consumer; show why losing a capability would be needed. [Longer-term proposal](https://github.com/XTLS/Xray-core/pull/6877#issuecomment-5970307060) · [Specific review](https://github.com/XTLS/Xray-core/pull/7357#issuecomment-7242824800)
- **DNS and optional features.** Simplifying dependency setup can change startup or replacement behavior. Trace the actual resolver through construction. Check the optional feature present and absent, plus the genuinely required dependency missing. [Merged resolution change](https://github.com/XTLS/Xray-core/pull/4206)
- **Public API and native I/O.** Introduce a capability at its real use site when other consumers can continue without it. A genuine migration retires old execution through every migrated consumer. For example, when a route keeps the first UDP destination, verify A/B/A on the same live route while each packet retains its actual endpoint. [Optional capability](https://github.com/XTLS/Xray-core/pull/5288) · [Task-specific UDP contract](https://github.com/XTLS/Xray-core/pull/7364#issuecomment-7147386144)

- **Performance under contention.** A short request competing with a large transfer can suffer even when total throughput rises. Qualify the stated workload with the competing operation active. Identify the extra wait at the caller before changing batching or scheduling. [XDRIVE workload clarification](https://github.com/XTLS/Xray-core/issues/7208#issuecomment-7243095931)

## Target a historical question

Start with the shipped code and any supplied decision. Name the missing fact before looking up history, for example which existing consumer a proposed removal would affect. Search the matching part of [evolution](references/evolution.md) or search for the relevant local excerpts. Run the following from the tooling checkout. After a fresh installation the cache can be empty. Refresh the single public thread when current state, attribution or edited language changes the recommendation.

~~~text
python -B .agents/skills/xray-upstream-direction/scripts/search_history.py search --repo Xray-core --number 7357 --author RPRX --limit 3
python -B .agents/skills/xray-upstream-direction/scripts/refresh_thread.py https://github.com/XTLS/Xray-core/pull/7357
~~~

If the cache misses or no thread number is known, discover a public thread by
symbol and behavior. For example, for a change involving vectored writes:

~~~sh
gh api -X GET search/issues -f 'q=repo:XTLS/Xray-core writev in:title,body,comments' -f per_page=5 --jq '.items[] | [.html_url,.title] | @tsv'
~~~

Open the relevant result and its linked PR or Discussion. Reuse an already
verified statement when it settles the question. Check its author, date, scope, shipped change and relevant follow-up. Where only an open proposal exists, record it as such. Keep private inputs out of public searches. [Cache and coverage](references/source-inventory.md).
