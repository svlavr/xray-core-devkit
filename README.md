# Xray Core DevKit

[English](README.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

Develop and review Xray Core with Codex. Set up the DevKit once and point each session at an explicit Xray Git checkout. Use the same 23 skills, 21 specialist roles and source-scoped analysis tools for upstream changes, pull requests and your own Xray fork.

The coordinator uses the [Xray Core design direction](.agents/skills/xray-upstream-direction/SKILL.md) from the first design choice through review. Its [decision history](.agents/skills/xray-upstream-direction/references/evolution.md) explains where compatibility, ownership and retirement decisions have changed.

## Start here

1. Download the [DevKit ZIP](https://github.com/svlavr/xray-core-devkit/archive/refs/heads/main.zip) or clone this repository.
2. Follow the setup and two-PR example for Windows. [English guide](docs/INSTALLATION.md) · [Руководство](docs/ru/GUIDE.md) · [中文指南](docs/zh-CN/GUIDE.md)
3. Open a session for the exact checkout and verify its branch, commit and Go workspace. [Configuration](docs/CONFIGURATION.md) · [Go and MCP analysis](docs/ANALYSIS.md)

The baseline uses Python, Git, Go, Codex and gopls. Add Repomix, GitNexus and other analyzers when the task needs them. [Dependencies](docs/DEPENDENCIES.md)

## What changed

- **One toolkit for multiple branches.** DevKit setup writes its generated settings in the DevKit directory. Worktrees stay in the selected Xray repository. Use `session.py --source` to bind the current worktree and `source_worktree.py --repo` to prepare another one.
- **Upstream development and review.** Identify the actual Xray source and normal call path, test behavior at its consumer, and use project precedents with links to public decisions. The RPRX and Fangliding perspectives are separate review roles. [Skills and roles](docs/README.md#skills-and-roles) · [Reviewer examples and original sources](docs/FILES.md#upstream-reviewer-examples)
- **Task-based orchestration.** The coordinator selects independent jobs for the current work. The configured ceiling is 23 native children, subject to the host's available slots. The included ordinary profiles use Sol 6.2 High. Astra 6.2 High covers a specifically unresolved technical question. [Model routing](docs/MODEL_ROUTING.md)
- **Existing installations.** Follow the transition guide to preview the retirement of old DevKit-managed files and preserve local changes. The previous distribution remains available by commit. [Migration](docs/MIGRATION.md) · [Previous version](https://github.com/svlavr/xray-core-devkit/tree/62b0f676a565210999b8ecfc2de39aef3dacc71f)

The [documentation index](docs/README.md) covers tests, source evidence, optional Linux workers and distribution maintenance. See the [license](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md).
