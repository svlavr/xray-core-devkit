---
name: xray-meow-review
description: Design or review Xray changes where resolver selection, cache state or Lua policy changes a routing or outbound result. Use for cross-component DNS behavior, priority and fallback, or recursive resolution.
---

# DNS policy across Core components

For design or review, trace the changed decision to the DNS answer, selected route or outbound observed by the caller. Pick the case that distinguishes the proposed behavior. Paths and examples below refer to Core `ded8443f`; inspect their equivalents at the assigned revision.

**Parallel selection.** In `infra/conf/dns.go`, `buildPolicyID` includes the server tag in the policy key. In `app/dns/dns.go`, `parallelQuery` starts lookups concurrently, while `makeGroups` groups adjacent sorted clients with equal policy IDs. Removing the tag from the key can put differently routed servers in the same race even when both tags are still present on the servers.

Use two loopback resolvers returning distinguishable A records. Disable cache, give the servers different tags, and hold the preferred resolver on a gate so the fallback can reply first. Observe the caller's result before and after releasing the gate:

~~~text
preferred pending, fallback has B   => no result yet
preferred returns A                 => deliver A
preferred fails, fallback has B     => deliver B
same tag and otherwise equal policy => fast B can win while A is pending
~~~

**Cache inheritance.** In `app/dns/dns.go`, the per-server field is optional:

~~~go
disableCache := config.DisableCache
if ns.DisableCache != nil {
    disableCache = *ns.DisableCache
}
~~~

With global `disableCache: true`, query the same A record twice within its TTL. For a cache-capable server, omission should cause two upstream queries; explicit per-server `false` should cause one. For stale serving, expire A separately from AAAA. Observe the immediate returned family, TTL and error, then whether refresh supplies the next answer.

**Resolver-origin traffic.** Trace the upstream server's own connection through tagged dialing, routing, and the selected outbound. For a domain target with `targetStrategy` enabled, compare an ordinary request with one marked `SkipDNSResolve`. The outbound handler preserves the marked domain at that step. Freedom logs a warning for its separate socket resolution strategy; the marker alone does not establish an end-to-end bypass. Count reentries into the pending resolver and record the final dial target for both requests. Include the route script if it initiates lookups.

**Lua policy.** A file script that delegates to the first configured server can return its complete result:

~~~lua
local server = require("xray.dns").Servers[1]
function HandleDNSQuery(domain, ipv4, ipv6, fake)
    return server:Query(domain, ipv4, ipv6, fake)
end
~~~

Use a static-host miss, a distinguishable upstream IP and TTL, and a controlled error. On a static-host IP hit the script should receive zero calls. Omit the script to exercise native selection. For configuration changes, also check startup rejection of conflicting native options or unsupported script forms. From the assigned checkout, the existing Lua checks are:

~~~sh
go test -count=1 ./app/dns -run '^(TestDNSScriptQuery|TestDNSScriptRejectsInvalidStartup)$'
~~~

Report the concrete input, expected and observed outcome, and the remaining gap once in the protocol review. Use [decision history](references/decisions.md) when attribution, edited wording or a later upstream change matters.
