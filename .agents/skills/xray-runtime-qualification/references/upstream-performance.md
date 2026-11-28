# Upstream performance cases

Use the relevant example to choose a workload and a correctness control. Carry
the measured baseline, active caller and causal question into today's comparison.
The historical patches and author-reported results establish their own scope.
RPRX singled out Artem Lytkin (`4RH1T3CT0R7`) for performance optimization,
and separately asked him to clarify transport internals even outside hot paths.
[Performance recommendation](https://github.com/XTLS/Xray-core/issues/7115#issuecomment-6116638308) · [Architecture request](https://github.com/XTLS/Xray-core/pull/7118#issuecomment-6095871916)

- **Name the fast-path selector.** Lytkin's #7179 transfers eligible in-order
  Linux TUN TCP segments through existing Xray buffers. Small and out-of-order
  segments, UDP and ICMP retain their copy path. His veth upload results improved,
  while download and bandwidth-constrained cases stayed similar. Check classified
  packet or segment sizes, ordering and explicit fallback delivery. Record OS,
  offload, direction, stream count, link constraints and CPU per unit of delivered
  work. A faster local transfer needs another observation to establish a WAN gain.
  [Authored patch](https://github.com/XTLS/Xray-core/commit/557657b57664630d3b6fcbbe80f1f0d956426c90) · [Reported workload and results](https://github.com/XTLS/Xray-core/pull/7179)
- **Measure memory and lookup costs at the relevant boundary.** In #6821
  Lytkin's matcher packs retained patterns and values into contiguous storage.
  The #6867 follow-up independently measures build peak, steady heap and mobile
  physical footprint. It reports a slower internal matcher benchmark alongside
  improvements in actual lookups and compares answers against baseline. When
  changing storage or indexes, pin data set, hit and miss mix, CPU, OS and process
  or cache warmup. Check cold build, retained objects, steady lookup and device
  footprint when affected. Verify unusual inputs, parser parity and both matches
  and misses before crediting a gain.
  [Initial patch](https://github.com/XTLS/Xray-core/commit/2953d447340fe9dfef5b1dbfe36a5e86e15e26c4) · [Follow-up patch](https://github.com/XTLS/Xray-core/commit/6243d2a26e1136fc73a2b9cd5d9a8331a6d28ecc) · [Results and controls](https://github.com/XTLS/Xray-core/pull/6867)
- **Qualify the full native consumer before expanding reuse.** In #7130
  Lytkin's TUN stack replacement tests transfer, reordering, retransmission
  and close. #7156 extends the implementation to WireGuard and MASQUE afterwards.
  Before selecting that pattern for a new feature, name the existing owners,
  the first consumer and the specific deployment benefit. Check wire and failure
  behavior for each additional consumer before claiming equivalent performance.
  [First implementation](https://github.com/XTLS/Xray-core/commit/70ef97d5642551d579576aa4cc67a675cf5ee9bf) · [Consumers added later](https://github.com/XTLS/Xray-core/commit/8703fdb101471b8f0efbd3584c47494dc4cd079a)

Public PR and commit metadata link these examples to GitHub account ID
`146867384`. The cited changes have no visible AI authorship markers. Apply
the same [provenance checks](../../xray-upstream-authoring/references/provenance.md)
when adding another source.
