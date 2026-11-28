---
name: xray-protocol-compatibility
description: Qualify a changed Xray config, proxy, transport, DNS/routing or wire seam through a real consumer or named peer. Use for targeted compatibility claims.
---

# Qualify the changed protocol path

Name the source revision, supported input and peer/options under the current
contract. Trace the changed part of config decode/Build/Start through the
selected proxy, dispatcher/outbound, resolver/transport and native consumer.
Main uses `mu_protocol_reviewer` when an independent compatibility question
adds evidence. Compiler-aware analysis can resolve a shared Go owner if the
call path remains unclear.

Example: trace `queryStrategy` from `infra/conf/dns.go` into the selected
resolver in `app/dns`. Compare omitted and explicit `UseIPv4` settings using
distinguishable A and AAAA answers. Check the requested family and lookup result. If a changed default
appears to work only because both answers are usable, add a control with
only the family the changed path should reject or omit. Assert the caller's
observed result and, where routing is affected, the selected path.

For cross-component resolver policy or scripting, apply the assigned [Meow review criteria](../xray-meow-review/SKILL.md) at the same consumer. A family-only parser check or an unrelated wire change can use this guide alone.

Use the scenarios implicated by the change. Handshake acceptance, peer
identity, connected transport, framing and delivered payload need observations
at their own boundaries. For frame/packet changes check boundary lengths,
partial I/O, truncation, ordering and packet destinations when relevant.
For a changed fault path, inject a resolver failure, peer reset or blocked
write at the named boundary and observe caller-visible failure, cleanup and
a retained peer/route when relevant. Use authorized fixtures and controlled,
redacted captures. Name unsupported or untested peer combinations.

For updates, compare pinned baseline and candidate through the affected
consumer and peer. Reuse exact matching observed checks. Assign an authorized
experiment if an unresolved case can decide. Use runtime qualification only
if ownership, trust, build/ABI or cost changes that conclusion. Report source,
settings, peers, actual observations and untested conditions. Keep loopback,
named-peer, live-network, artifact/device and release evidence distinct.
