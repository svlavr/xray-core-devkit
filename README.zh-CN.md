# Xray Core DevKit

[English](README.md) · [Русский](README.ru.md) · 简体中文

Xray Core DevKit 是一套面向 Xray-core 的 Codex 开发工具。它提供 **24 项技能和 21 种代理角色**，用于理解 Go 代码、设计和验证改动，以及准备和审查 PR。安装一次后，可用同一套配置在上游源码、指定 PR 和你自己的 Xray fork 之间切换。

## DevKit 如何处理任务

用所选的对话语言说明你希望实现的结果。协调者会选择相关技能。任务适合并行处理时，各专业代理会收到同一个源码版本。代理之间的任务说明与审查报告使用英文。

- **理解改动。** 协调者沿调用路径追踪配置或输入，直到使用方能观察到结果。移除旧机制前，先确认哪些调用方仍依赖它，以及今后由哪个组件承担相应职责。[Xray 架构方向](.agents/skills/xray-upstream-direction/SKILL.md) · [决策记录](.agents/skills/xray-upstream-direction/references/evolution.md)
- **查清疑问。** 要判断某个版本的实际行为，先看所选源码。如果设计取决于维护者的意见，协调者会查阅已有的决策记录。需要确认最新状态时，会查看原始 issue、PR 或评论。如果测试推翻了设计，或旧机制仍在运行，协调者会先复用已有证据；若仍缺少可行方案，再主动查找相关的公开讨论和 PR。例如，在询问是否已有嵌套负载均衡器的开发计划时，即使没有提供编号，协调者也找到了已关闭的 RFC 和维护者的回复。[RFC 与维护者回复](https://github.com/XTLS/Xray-core/issues/7512#issuecomment-7242778070)
- **验证结果。** 如果新增备用 DNS 服务，需要确认实际查询能够到达该服务，并检查默认配置下的解析行为是否保持一致。如果变更涉及构建或 ABI，则应在声称支持的平台上加载生成的组件。最终报告列出源码版本、实际执行的检查以及仍待验证的部分。

在判断改动是否可以提交审查之前，协调者会检查哪些调用方已采用新方案，以及旧路径在什么条件下仍会执行。如果实际结果与约定不符，报告会先说明受影响的具体情形。已经约定保留的回退路径无需再次确认。

如果 Desktop 无法启动命令行环境，协调者仍可通过可用的 MCP 查看所选源码，或在 GitHub 上核实公开决策。仍需依赖命令行完成的构建、修改或测试会在结果中说明。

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
- DNS 策略、缓存或 Lua 会影响路由或出站时，协调者可以让现有的协议审查代理使用 [Meow 技能](.agents/skills/xray-meow-review/SKILL.md)。
- 查看两种专项审查技能的 Go 示例和原始讨论。 [RPRX 与 Fangliding](docs/zh-CN/GUIDE.md#审查示例)
- 用过旧版安装器时，可以先查看逐文件迁移清单。 [从 1.x 迁移](docs/zh-CN/GUIDE.md#从-1x-迁移)
- 可以通过原提交访问旧版代码和安装说明。 [1.x 版本](https://github.com/svlavr/xray-core-devkit/tree/62b0f676a565210999b8ecfc2de39aef3dacc71f)
