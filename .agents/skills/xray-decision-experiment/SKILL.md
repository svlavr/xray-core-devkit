---
name: xray-decision-experiment
description: Resolve a material Xray design or behavior uncertainty with a bounded experiment through the real caller. Specify a discriminating control and preserve the actual result.
---

# Run the check that can decide

State one unresolved claim, the viable explanations and the observation that
would disprove each. Reuse matching source/consumer receipts. Compare the
smallest baseline and candidate that hold constant the relevant input,
configuration, workload and peer. Include a known-broken control when the
decision depends on the evaluator rejecting a wrong result. A missing result,
timeout or non-finite measure stays failed or unknown.

Example: a patch moves the owner of a link writer. Feed a fixed packet sequence
through the assigned caller, record delivered packets and destination metadata,
then stop the downstream path while a writer is waiting. Compare whether the
caller returns and the writer releases its buffer. For a concurrent test, drive
the transition with synchronization and a deadline. An intentionally delayed
consumer can verify that the test actually exercises the waiting path.

Main can run a coupled check or assign `mu_test_architect` when the assertions
need independent design. An authorized `mu_go_worker` can run it with an exact
experiment write set. External execution uses `kind=implement`; independent
advice uses `kind=review` with the named profile. Supply source and build,
operation, input, predicted outcomes, bounded resources and owned scratch.
Use `resource_guard.py` and serialize competing heavy resources.

Keep the actual command, source/settings, exit and relevant output for each
attempt. Attribute observed differences only after checking the control and
comparing the same boundary. If noise can reverse a cost decision, repeat or
use a held-out case and retain failed samples. Return the result to the design
and review owners whose decision it affects. Verify the stable integrated
consumer before closing the implementation. Device, network and release
claims retain their own observation boundaries.

Use the [failure and byte controls](references/network-failure-and-bytes.md)
when partial I/O, buffers, routing or network faults define the decision.
