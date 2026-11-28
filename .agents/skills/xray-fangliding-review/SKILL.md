---
name: xray-fangliding-review
description: Review an Xray change through its real entrypoint and observable wire, config or lifecycle behavior using Fangliding's public precedents when relevant.
---

# Fangliding-informed review

1. Bind the source revision, intended behavior and ordinary entrypoint. Capture the effective config or the two peer versions when they decide reachability. Use an existing reproducer when it actually calls the changed path.
2. Trace the disputed value from its producer through the changed boundary to its consumer. Establish which bytes, endpoint or generation the caller sees. For performance, identify what work, copies or simultaneously resident memory actually change.
3. Pair the failing case with a nearby passing case. Compare both against the relevant baseline. Distinguish source evidence, an executed outcome and an unrun case. For a reported defect give the exact path, trigger, consequence and a focused check. A clean control earns a clean verdict.

## Worked example: bytes already consumed by the parser

In `proxy/http/server.go` trace `http.ReadRequest` to `handleConnect`. Passing only `buf.NewReader(conn)` to the tunnel can drop bytes already in the parser buffer. The native caller puts those bytes ahead of the underlying connection before dispatch. The central shape is:

~~~go
reader := buf.NewReader(conn)
if len(pending) != 0 {
    reader = &buf.BufferedReader{Reader: reader, Buffer: pending}
}
link := &transport.Link{Reader: reader, Writer: buf.NewWriter(conn)}
~~~

Here `pending` is the `buf.MultiBuffer` extracted from precisely the unread parser bytes. Have a scripted reader return the CONNECT request and payload prefix on the first read. Check that the parser leaves exactly the prefix in its buffer before entering the tunnel handoff. Supply the suffix in a later read and require both payload parts exactly once and in order. Keep a CONNECT with no pending bytes as the control. A refactor can use another representation if both paths pass and byte custody stays clear. [HTTP CONNECT handoff in public Xray](https://github.com/XTLS/Xray-core/blob/ded8443fee25bcaf5ae30f49d661199aef625cb8/proxy/http/server.go#L173-L196)

For an ownership variant, a late cleanup for an old UDP entry must leave a replacement using the same key alive. Compare entry identity at removal and run the install-new / retire-old order deterministically. A close test with one entry misses the case. [Fangliding's UDP cleanup fix](https://github.com/XTLS/Xray-core/pull/4899)

For configuration or DNS, trace a non-default input to the actual resolver, route and dial destination as applicable. For a control API, exercise the operation from an external caller and check who owns the affected state. For example, removing one inbound's user should leave a counter still owned by a second inbound usable. [Shared counter review](https://github.com/XTLS/Xray-core/issues/3390#issuecomment-2474613114)

## Evidence on demand

A current caller and matched checks are sufficient for ordinary findings. Read the matching paragraph of [review evidence](references/evidence.md) for a behavior precedent or of [code practice](references/code-practice.md) for a mechanism. Search the [authored PR index](references/authored-prs.md) by symbol or PR number when the example is absent. Verify the one public source needed when a claim depends on contested wording, attribution or a later change. A detached reviewer uses assigned evidence and asks the coordinator for the one missing excerpt. Report scope, assumptions and observation in your own voice.
