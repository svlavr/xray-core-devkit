---
name: xray-solution-research
description: Find and compare practical Xray mechanisms for a named integration, behavior or dependency decision. Use pinned sources and their actual consumers before adopting code.
---

# Research the choice that could change implementation

State the required observable result, current caller and one question that
could reverse the choice. Inspect the existing native implementation first.
Compare a direct local change and a concrete external implementation where
each is plausible. Check the relevant function and test on the exact revision,
the dependency/license conditions that affect adoption, and what behavior
would still need to be built and verified in Xray.

Example: if a stream refactor proposes a new relay, inspect the existing
dispatch path and compare who already owns the reader/writer, targets packet
delivery and handles interrupted I/O. Select examples with the same lifetime
or buffering obligation. An external stream helper with different close
semantics cannot settle whether Xray's selected caller retains its completion
contract. A bounded consumer check can decide that open fact.

Use local gopls/source for ownership, pinned upstream code/tests for behavior,
and public documentation or discussions for a material API/default/author
claim. Confirm the actual query reaches the required content. Use only public
identifiers in public searches. Record exact refs and meaningful counterexamples.
Compare old/new versions at the real config/peer/consumer seam when adoption
depends on compatibility.

Main may parallelize independent native, external or validation-feasibility
questions. A researcher returns the supported options and decision, with the
consumer/build inputs, relevant ownership/costs, remaining gaps and the
smallest observation that could settle them. Use a focused source lookup
for a clear repair. Stop collecting when another source cannot change the
choice. Route a live decisive check to the authorized experiment owner.
