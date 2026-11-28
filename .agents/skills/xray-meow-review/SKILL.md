---
name: xray-meow-review
description: Design or review Xray changes where resolver selection, cache state or Lua policy changes a routing or outbound result. Use for cross-component DNS behavior, priority and fallback, or recursive resolution.
---

# DNS policy across Core components

Start at the input that causes a decision. Follow it through the actual lookup, the rule or script selecting the next component, and the outbound that receives the result. Record the effective configuration, address family and cache state. Show what changes for an ordinary request and for a request issued by the resolver itself. Select the case below that can distinguish the proposed behavior.

**Parallel queries.** In `app/dns/dns.go`, follow `sortClients`, `makeGroups` and `parallelQuery`. At the reviewed revision queries can start together, but eligible answers from different policy groups have priority order. Within the current group a successful answer can win while another server is pending. A global first-success return would silently change the policy.

Exercise this with two distinguishable addresses, no live cache hit, and deterministic completion signals:

~~~text
preferred group pending; fallback group returns B  => keep waiting
preferred group returns A                          => deliver A
preferred group fails, fallback already has B      => deliver B
same group: one succeeds while its peer waits      => deliver the ready answer
~~~

If the change also touches caching, separate a miss, a fresh match and an expired entry for the requested address family. For optimistic caching check the immediate result and the later refresh independently. If global and per-server cache settings interact, exercise omission and explicit false at the consumer.

**Resolver-origin traffic.** Trace the name server's own connection through tagged dialing, router and the selected outbound. An ordinary domain lookup can be legitimate; another lookup for the still-pending resolver request can form a cycle. At the cited revision the outbound handler skips `targetStrategy` for a marked DNS-origin request, while Freedom warns about its socket resolution strategy. Check each consumer separately. Lua policies that initiate another lookup must account for the origin marker too. Count resolver calls and record the actual destination for both origins. Check an independent upstream as a control. Different strategy fields can be handled at different owners.

**Scripted policy.** Static host records, the native resolver and the configured DNS script have distinct paths. Use a host miss to reach the script, verify which server it queried and check the IP/TTL or error observed by the real caller. Keep a host hit and an omitted script as controls where relevant. For a capability change test a supported file script, conflicting native options, startup failure and the default policy at the target revision. [Shipped lookup and group selection](https://github.com/XTLS/Xray-core/blob/ded8443fee25bcaf5ae30f49d661199aef625cb8/app/dns/dns.go#L275-L305)

These criteria can inform design before editing or a scoped finding on a reviewed change. Reuse the protocol reviewer's caller trace and report the input, predicted result and observed outcome once. For a disputed historical claim, consult [Meow's decisions and their limits](references/decisions.md) and refresh only the source that could change the conclusion.
