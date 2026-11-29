# Xray Core DevKit

[English](README.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

Develop and review Xray Core with Codex. Set up the DevKit once and point each session at an explicit Xray Git checkout. Use the same 24 skills, 21 specialist roles and source-scoped analysis tools for upstream changes, pull requests and your own Xray fork.

## Start here

1. Download the [DevKit ZIP](https://github.com/svlavr/xray-core-devkit/archive/refs/heads/main.zip) or clone this repository.
2. Follow the setup and two-PR example for Windows. [English guide](docs/INSTALLATION.md) · [Руководство](docs/ru/GUIDE.md) · [中文指南](docs/zh-CN/GUIDE.md)
3. Open a session for the exact checkout and verify its branch, commit and Go workspace. [Configuration](docs/CONFIGURATION.md) · [Go and MCP analysis](docs/ANALYSIS.md)

The baseline uses Python, Git, Go, Codex and gopls. Add Repomix, GitNexus and other analyzers when the task needs them. [Dependencies](docs/DEPENDENCIES.md)

## How the DevKit handles a task

Describe the outcome in your chosen chat language. The coordinator selects the relevant skills and, when independent work is useful, assigns specialists to the same source revision. Internal assignments and review reports use English.

- **Understand the change.** The coordinator follows the affected value or resource from configuration or input through its caller to the observable result. Before removing a legacy component, it checks who still uses it and who will take over its responsibilities. [Xray design direction](.agents/skills/xray-upstream-direction/SKILL.md) · [Decision history](.agents/skills/xray-upstream-direction/references/evolution.md)
- **Resolve uncertainty.** Questions about code behavior start with the selected revision. When a decision depends on maintainer intent, the coordinator consults the relevant recorded decision and checks the original issue, PR or comment if its status matters. If a design fails its deciding check or leaves the old mechanism in place, the coordinator reuses the evidence already gathered and searches related public issues and PRs when an alternative is still missing. For example, asking whether nested balancers are on the roadmap led it to the closed RFC and the maintainer's reply without a PR number in the request. [RFC and reply](https://github.com/XTLS/Xray-core/issues/7512#issuecomment-7242778070)
- **Verify the outcome.** A DNS fallback change calls for a query that reaches the new provider and a control that preserves the default lookup. A build or ABI change calls for loading the resulting artifact on the claimed target. The final report identifies the revision, the checks actually run and any remaining gaps. [Workflow](docs/WORKFLOW.md)

Before calling a change ready, the coordinator checks which callers use it and when an earlier path still runs. If the candidate falls short of the agreed result, the report opens with the affected case. An already agreed fallback stays within scope.

If Desktop cannot start its shell, the coordinator can still inspect the selected source through an available MCP or verify a public decision on GitHub. It reports any build, edit or test that still needs the shell.

## What changed

- **One toolkit for multiple branches.** DevKit setup writes its generated settings in the DevKit directory. Worktrees stay in the selected Xray repository. Use `session.py --source` to bind the current worktree and `source_worktree.py --repo` to prepare another one.
- **Upstream development and review.** Identify the actual Xray source and normal call path, test behavior at its consumer, and use project precedents with links to public decisions. RPRX and Fangliding have dedicated review roles. When DNS policy, caching or Lua affects the selected route or outbound, the existing protocol reviewer can use the [Meow skill](.agents/skills/xray-meow-review/SKILL.md). [Skills and roles](docs/README.md#skills-and-roles) · [Reviewer examples and original sources](docs/FILES.md#upstream-reviewer-examples)
- **Task-based orchestration.** The coordinator selects independent jobs for the current work. The configured ceiling is 23 native children, subject to the host's available slots. The included ordinary profiles use Sol 6.2 High. Astra 6.2 High covers a specifically unresolved technical question. [Model routing](docs/MODEL_ROUTING.md)
- **Existing installations.** Follow the transition guide to preview the retirement of old DevKit-managed files and preserve local changes. The previous distribution remains available by commit. [Migration](docs/MIGRATION.md) · [Previous version](https://github.com/svlavr/xray-core-devkit/tree/62b0f676a565210999b8ecfc2de39aef3dacc71f)

The [documentation index](docs/README.md) covers tests, source evidence, optional Linux workers and distribution maintenance. See the [license](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md).
