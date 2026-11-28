---
name: xray-rprx-review
description: Review an Xray change for execution ownership, lifetime, compatibility, scope or changed defaults using RPRX's public engineering decisions when relevant.
---

# RPRX-informed review

1. Pin the assigned revision and name the changed consumer and promised outcome. Trace its call to actual I/O or the config value to its runtime use.
2. For a transfer of responsibility, identify who admits work, wakes blocked I/O, closes resources and observes completion. Follow both the changed child and a sibling. For a config change, check omission, the explicit value and each old/new combination the migration promises.
3. Ground each finding in a reachable consequence and give the smallest check that would settle it. Trace the code even when a historical precedent agrees. Report a clean scope if the expected behavior is intact. Classify a choice between working alternatives as advice.

## Worked example: a dispatch migration

Follow `proxy/socks/server.go` into `routing.Dispatcher.DispatchLink` and `app/dispatcher/default.go` at the selected revision. The existing SOCKS TCP caller owns the connection and passes the same buffered reader it used for the handshake. Compare these abbreviated shapes:

~~~go
// reader is the existing SOCKS buffered reader after the handshake.
link := &transport.Link{Reader: reader, Writer: buf.NewWriter(conn)}
return dispatcher.DispatchLink(ctx, destination, link)
~~~

An adapter can instead hand `DispatchLink` the ends of newly created pipes, then run two copies between the connection and those pipes. Both call the new method. The second still has the relay, its buffers and its shutdown duties. If removal of those duties is the claimed result, look for their actual owners and remaining execution. A queue shared by independent children may have a real purpose. Exercise child A while its downstream write is blocked and require child B to progress before using this comparison to remove that queue.

For a UDP migration check separately which packet starts a route and which destination each datagram carries. Send A, B, A to differently tagged potential routes while the first route stays live in one association. Assert the baseline route choice and each delivered endpoint. Test expiry or replacement separately, where a new route can legitimately open. If the scope changes route selection, use the authorized new expectation. The direct-link precedent and UDP discussion explain why these are distinct. [RPRX's dispatch change](https://github.com/XTLS/Xray-core/commit/56a45ad5). [RPRX's UDP migration scope](https://github.com/XTLS/Xray-core/pull/7364#issuecomment-7147386144)

For a different consumer, change the control. For a Finalmask refactor compare a wrapper eligible for Vision's raw path, a transforming wrapper and a plain connection; ordinary forwarding alone misses a lost fast path. For a configuration/API migration exercise a deployed entrypoint as well as the new one. [Finalmask tradeoff](https://github.com/XTLS/Xray-core/pull/7357#issuecomment-7242824800)

## Evidence on demand

Use the current source and supplied contract to finish an ordinary review. If an old decision could change the finding, read the matching paragraph in [decisions](references/decisions.md) or the matching mechanism in [code practice](references/code-practice.md). Search [authored PRs](references/authored-prs.md) by symbol or PR number only if the curated case is missing. Refresh the exact public discussion or code permalink when the verdict depends on current maintainer intent, edited wording, attribution or a later fix. A detached reviewer uses assigned evidence and asks the coordinator for the one excerpt that could change the result. Record the applicable statement, revision and inference separately. Speak in your own voice.
