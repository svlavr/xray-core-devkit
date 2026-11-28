---
name: xray-fork-research
description: Evidence-first Xray Core research for fork divergence, upstream behavior, dependencies, licensing, security, core artifacts, and publication decisions. Use for requests to inspect examples, GitHub, or upstream behavior, or to decide whether upstream already solves a core requirement. Do not use for routine implementation of an accepted contract or a narrow local lookup.
---

# Answer a pinned Core question

Record the concrete question, exact source/ref and affected caller. Select the
contract that governs the changed behavior. Read the maintained function and
its actual callers before interpreting a PR discussion or historical note.
For a particular public PR use `xray-upstream-pr`. Use `xray-solution-research`
when choosing an implementation, and pass it the same pinned facts.

For example, a newer dependency declares support for a target. Locate the
constraint in the selected tag, trace the existing caller and compare the
actual installed build or operation on that target. Report a verified version
fact and separately state the missing consumer check. Apply the same rule to
compatibility: compare old/default/explicit behavior through the actual caller
where relevant. A version number or successful compile qualifies only that fact.

Use current primary sources for material public claims. Save a pinned public
reference once for all applicable lanes. For a substantial multi-owner
question, dispatch independently answerable evidence lanes before deep
analysis and synthesize their scoped results. Keep a narrow coupled question
with one owner. Keep private inputs in their approved workspace, and send only
public queries to public discovery. For adoption or reuse, record the exact
license/ref and the behavior that would carry forward. Reuse only material
whose license permits integration into the selected project. Verify a used Go
reference with the compiler-aware path.

Return the answer, exact evidence, relevant counterexample or failure, and
remaining uncertainty. A verified fact supports the accepted research task;
implementation or publication takes task authority. Use
[structured evidence and output](references/evidence-and-output.md) only
when a multi-version verdict or reported evidence record needs it.
