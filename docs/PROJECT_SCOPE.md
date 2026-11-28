# Select the source and the task

Xray Core DevKit is a standalone Codex toolkit for repositories using the `github.com/xtls/xray-core` Go module. Use the directory containing `devkit.py` for setup, agent profiles and maintenance. Use the explicitly selected Xray Git checkout for source work. [Installation](INSTALLATION.md)

## Source assignment

Record the repository URL or provenance, source root, branch or PR, exact head and any intentional local changes. Add the comparison base when reviewing a diff. Recheck the root and commit returned by `session.py --source <checkout> --source-info` and the actual Go workspace. Keep the same root for reads, patches, Git operations and tests. Use the exact root when delegating work. [Configuration](CONFIGURATION.md)

For a new public PR worktree, select a public repository explicitly and verify the fetched head against the observed PR head. For development in a user-owned Xray fork, explicitly select that repository and its intended branch/commit. Both use the same tooling directory. [Two-PR example](INSTALLATION.md#2-select-the-exact-source-revision)

## Task authority

State the outcome, the behavior that must survive and the allowed edit paths. Assign a single writer per set of overlapping files. Independent readers identify the revision or dirty overlay they saw. Use the selected repository's own instructions and the user's current assignment to resolve scope, authorizations and publication policy. [Workflow](WORKFLOW.md)

Approval to inspect a PR is read-only. Approval to prepare a change covers the requested source work. Publishing, opening or updating a PR, tagging a release or exporting a tree requires the user's corresponding authorization and an explicit destination. Source accounting, filtered export and prepared external queues are available workflows when selected separately. [Accounting and export](ACCOUNTING_AND_EXPORT.md) · [External orchestration](ORCHESTRATION.md)
