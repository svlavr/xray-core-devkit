---
name: xray-runtime-qualification
description: Qualify a changed Xray owner, trust boundary, build target or measured hot path. Select the applicable specialist and check the actual consumer.
---

# Select qualification by the claim

Pin the changed owner and selected source/contract. Read the relevant method
only for a consequential question, and reuse matching specialist receipts.

- Admission, retirement, locking, callback, shared-carrier or blocked-I/O
  evidence. Use [concurrency](references/concurrency.md) with
  `mu_concurrency_reviewer`.
- Untrusted input through authorization, parser, routing, identity or
  sensitive sink. Use the defensive [security review](references/security.md)
  with `mu_security_reviewer`.
- Target/tag/CGO, generated/assembly path, compile/link, binary load or ABI.
  Use [build](references/build.md) with `mu_build_qualifier`.
- Measured hot-path or capacity cost. Use [performance](references/performance.md)
  with `mu_performance_reviewer`. On the same source/config and workload, compare
  correctness, allocations, latency distribution and throughput as implicated.
  Record sample and observation conditions for an improvement claim.

Example: for a pipe-writer change, fill the pipe, let a write wait, stop
its consumer and verify the writer returns with the contractually expected
error and buffer ownership. The nearby `TestPipeInterrupt` is a starting
control for interruption. Verify the new interleaving separately. A clean
race run alone cannot prove progress. Measure a changed hot queue only after
checking correctness in the same workload.

Main assigns only the owners of useful independent evidence. Use a test
architect when a new assertion needs independent design, and an authorized
worker for execution through the guarded runner. Protocol and wire changes
need the actual caller/peer observation. Use critical review for a genuine
interaction or a stable release decision. Apply the selected Android artifact
check when device or binding evidence is claimed. Report the changed boundary,
exact receipts, failed attempts and unresolved coverage without extrapolating
source, host, device or release results.
