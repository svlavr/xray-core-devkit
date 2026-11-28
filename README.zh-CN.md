# Xray Core DevKit

[English](README.md) · [Русский](README.ru.md) · 简体中文

Xray Core DevKit 是一套面向 Xray-core 的 Codex 开发工具。它提供 **23 项技能和 21 种代理角色**，用于理解 Go 代码、设计和验证改动，以及准备和审查 PR。安装一次后，可用同一套配置在上游源码、指定 PR 和你自己的 Xray fork 之间切换。

协调者在设计阶段和最终审查时使用 [Xray Core 架构方向指引](.agents/skills/xray-upstream-direction/SKILL.md)。[决策记录](.agents/skills/xray-upstream-direction/references/evolution.md) 说明了何时移除旧机制，以及哪些兼容性要求仍然有效。

## 快速开始

准备 Windows、Python 3.11 或更高版本、Git、Go 和已登录的 Codex CLI。当前锁定的 gopls 需要 Go 1.27 或更高版本。构建 Xray-core 时也需满足目标源码的 `go.mod` 要求。按 PR 编号操作的示例还用到 GitHub CLI（`gh`）。

把 DevKit 克隆到独立目录，或者解压下载的 ZIP。从包含 `devkit.py` 的目录运行以下命令。把工具目录改成你要使用的绝对路径。

```powershell
$tools = Join-Path $env:USERPROFILE 'xray-analysis'
python -B devkit.py verify
python -B .agents/scripts/dependencies.py install --tools $tools
python -B .agents/scripts/workspace.py setup --analysis-tools $tools --chat-language zh-CN
```

如果已有 Xray-core 工作副本，填入它的绝对路径。先检查打印出的工作目录、分支和提交，再启动会话。

```powershell
$source = Read-Host 'Xray-core 工作副本的绝对路径'
python -B .agents/scripts/session.py --source $source --source-info
python -B .agents/scripts/session.py --source $source --
```

安装工具和建立配置都在 DevKit 所在目录开始执行。打开第二个工作副本时，只需换用该目录的 `--source`。完整指南演示如何从 GitHub 创建两个独立 PR 工作树、查询 Go 符号，以及查看或更改会话语言。 [简体中文完整指南](docs/zh-CN/GUIDE.md)

- 需要 Repomix、GitNexus、deadcode 或 ast-grep 时，可按需安装。 [依赖说明（英文）](docs/DEPENDENCIES.md)
- 查看两种专项审查技能的 Go 示例和原始讨论。 [RPRX 与 Fangliding](docs/zh-CN/GUIDE.md#审查示例)
- 用过旧版安装器时，可以先查看逐文件迁移清单。 [从 1.x 迁移](docs/zh-CN/GUIDE.md#从-1x-迁移)
- 可以通过原提交访问旧版代码和安装说明。 [1.x 版本](https://github.com/svlavr/xray-core-devkit/tree/62b0f676a565210999b8ecfc2de39aef3dacc71f)
