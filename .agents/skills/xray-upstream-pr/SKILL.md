---
name: xray-upstream-pr
description: Explain or review an Xray Core upstream PR, determine what landed or overlaps current main, or prepare and verify an authorized upstream contribution.
---

Identify the requested result: explanation, review, wording, local patch, or publication. Pin the offered head and relevant base for an open PR. Compare the merge base to that head. For shipped behavior verify integration ancestry on the selected public main, use the applicable integration parent, then check any follow-up affecting the same caller. An open PR's merge SHA may name a synthetic test merge.

~~~text
gh api repos/XTLS/Xray-core/pulls/7460 --jq '{state,merged,merge_commit_sha,base:.base.sha,head:.head.sha}'
git ls-remote https://github.com/XTLS/Xray-core.git refs/heads/main
~~~

Read the changed files that implement the answer. Page the full PR diff only when required to establish scope. Read the particular review or comment whose wording could change the result. Check the exact permalink and who wrote it. A link we posted shows our citation. An incoming reference needs the other author's message. Confirm patch authorship separately from opening or merging a PR.

Use `session.py --source <public-tree> --source-info` to bind an existing checkout. A new worktree uses the fetched public ref and pinned expected head with `source_worktree.py --repo <public-repo> --target <tree> --branch <name> --start <fetched-sha> --expect <observed-sha>`. Check the source root, current head and source-tool identity. A private-fork observation needs reproduction or source evidence on official Xray before becoming an upstream claim. Build any authorized upstream patch from verified public ancestry.

## Worked example: review a Wintun GUID change

For #7460 trace the configured `guid` through config build and Windows adapter initialization. With an explicit nonsymmetric value such as `01020304-0506-0708-090a-0b0c0d0e0f10`, compare the GUID of a newly created adapter to the canonical text. An adapter already present under that name is a separate reuse case. Check that its existing GUID is retained. The omission path should preserve name-derived behavior. A parser test alone cannot answer which adapter or GUID Windows receives. Check the current main if the question is what users get now. [PR discussion and integration](https://github.com/XTLS/Xray-core/pull/7460)

## Finish the requested result

For a readiness verdict or PR description, check the exact head against the
agreed outcome. If only some inputs migrated, describe the condition, both
paths and any shared downstream step. Keep a local experiment or pending
user decision distinct from what readers can see in the published diff.

- **Review or revise.** Report the changed caller, observable outcome and deciding check. For an authorized revision confirm branch ownership and current feedback, preserve the PR's unrelated intent, and recheck affected behavior after base or head movement.
- **Extend or split.** Compare overlapping changes through their actual caller. Keep required prerequisites with the consumer unless each slice has independent behavior and verification. Use source and peer checks proportional to the change. Obtain independent functional review of stable material changes.
- **Publish.** Main needs authority for the specific repository, head or thread and action. A permission flag describes capability. When approval is requested, draft in the user's requested language and publish authorized wording in the language of the public thread. Recheck exact head, destination, diff and any reported check status, then verify the resulting URL, revision or comment text. For local-only work give the candidate path, revision and observed validation.
