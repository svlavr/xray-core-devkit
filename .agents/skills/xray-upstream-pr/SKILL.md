---
name: xray-upstream-pr
description: Explain what an open, closed or merged Xray Core PR adds to main, review it, assess overlap, or prepare an authorized revision or new upstream contribution from a clean public base. Use for real PRs and decisions about contributing, including splitting dependent work and following review feedback.
---

# Xray Core upstream pull requests

Use the current task wording and [upstream direction](../xray-upstream-direction/SKILL.md). Identify whether the user wants an explanation, review, proposed wording, local patch, or publication. Work through the authorized result. Review and proposal tasks produce conclusions or text in chat. Main owns selected writes and any public action. Repo permissions and `maintainer_can_modify` describe GitHub capability. Confirm actual head ownership and human authorization before editing or pushing an existing PR branch.

## Bind the source before deciding

Match the evidence to the question. To explain one option, check the PR state, the relevant change and its consumer at the requested revision. For a revision or integration decision, establish the head and base, ownership and applicable feedback. For publication, check the intended SHA and its check results. Treat comments as evidence with scope, date, and attribution. Distinguish who wrote a change, who merged it, and who linked to whom. An outgoing comment from our account establishes our citation. An incoming reference requires the other author's own permalink and context.

For an offered patch compare the merge base with the offered head. For a merged change compare the integration commit against its applicable base parent, verify ancestry in the target branch, and trace follow-ups on the requested public main. An open PR's API merge SHA can be a synthetic test merge. Pin today's target separately and check moved bases, replaced changes and branch conflicts against code, alongside the PR's recorded base. If GitHub or the local checkout cannot supply an exact object, state which comparison remains unverified.

Read-only GitHub anchors:

```text
gh api repos/XTLS/Xray-core/pulls/7460
gh api --paginate "repos/XTLS/Xray-core/pulls/7460/files?per_page=100"
gh api repos/XTLS/Xray-core/compare/BASE_SHA...HEAD_SHA
git ls-remote https://github.com/XTLS/Xray-core.git refs/heads/main
```

Use the [code-analysis workflow](../xray-code-analysis/SKILL.md) for a shared or exported Go boundary. For an existing tree, use the DevKit’s `session.py --source <public-tree> --source-info`. For a new one, fetch the observed public ref into a public source repository, use `source_worktree.py --repo <public-repo> --target <tree> --branch <name> --start <fetched-sha> --expect <observed-sha>`, then bind it. Verify the workspace and revision returned by the actual source tools. The live public PR archive or a separate source worktree can supply an exact diff. Recheck the captured head if a PR-scoped API or review link follows a moving branch.

## Choose the contribution boundary

- **Explain or review.** Describe what the ordinary caller gains or loses, default and explicit config, and the smallest proof that decides the finding. Use the shipped path for a question about current behavior. A third-party PR review can conclude clean, surface a concrete finding, or identify a missing check. A suggested comment names the observed consequence and how to confirm it. For example, check whether the configured GUID reaches new Windows adapter creation and what happens when a named adapter already exists. [Wintun GUID](https://github.com/XTLS/Xray-core/pull/7460).
- **Revise an open PR.** Identify the exact head, requested behavior and latest applicable feedback. Preserve unrelated changes and the PR's purpose. Reuse existing APIs where the actual callers can supply what they need. If the base moved, show the relevant overlap and repeat the affected checks on the rebased candidate. Preserve reviewer discussion and distinguish stale findings from ones that still apply. A flaky unrelated check calls for a matched clean baseline and the actual failed run. [Multiplex follow-ups](https://github.com/XTLS/Xray-core/pull/7364).
- **Extend, split, or propose a new PR.** Check current main plus overlapping open, merged and closed work. Prefer the active PR for the same reachable mechanism when its owner can incorporate the change. Split when a slice has its own real outcome, tests and review boundary. Keep an actual prerequisite with its consumer unless it can land independently. Use [comparison](../xray-upstream-direction/references/compare.md) when a second viable direction or PR boundary remains. An existing thread about the same subsystem warrants checking the exact causal path before calling an idea a duplicate. [HTTP/2 configuration discussion](https://github.com/XTLS/Xray-core/pull/7295) · [XDrive slot ordering discussion](https://github.com/XTLS/Xray-core/pull/7415).
- **Decide private versus public.** If the starting issue is in the fork, establish whether clean official Xray reaches the same failure or general capability gap. Use the ordinary caller and an adjacent control. Keep private policy, integration assumptions, and extension dependencies in the fork when upstream has no corresponding contract. For an authorized upstream patch, start at a verified public Git revision in an isolated worktree with public-only ancestry. Recreate the minimal transferable change and its validation from public source. The filtered public-fork CI export under `xray-public-ci` serves a separate consumer.

## Verify and complete

Route coding through [upstream authoring](../xray-upstream-authoring/SKILL.md) and exact change qualification through the existing stage routing. For refactors preserve decoded bytes, cancellation, and the old/new peer or config cases that traverse the changed boundary. For a stable material change obtain independent functional review. Give an author-informed reviewer a distinct upstream decision question when needed. Compare actual results, branch SHAs and remaining uncertainties before making a publishable claim.

Review comments and PR publication need authorization for the actual repository, target branch or thread, and action. When the user requests wording for approval, draft in their requested language. Publish the authorized wording in the language appropriate to the public thread. Before an authorized update recheck the head, target and intended diff. Verify the resulting GitHub URL, branch/SHA or comment text afterward. Report GitHub checks only for that head, with their actual state. If the rollout was local only, report the exact worktree, proposed diff and observed results.
