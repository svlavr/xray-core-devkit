# Xray Core DevKit 使用指南

[English](../../README.md) · [Русский](../../README.ru.md) · [简体中文首页](../../README.zh-CN.md)

## 第一次安装

下面的命令适用于 Windows PowerShell。先安装 Python 3.11+、Git、Go 和 Codex CLI，并用自己的账号登录 Codex。当前锁定的 gopls 需要 Go 1.27 或更高版本。构建 Xray-core 时也需满足目标提交的 `go.mod` 要求。如果 Go 允许自动下载工具链，可以由它选择合适的版本。按 PR 编号查询 GitHub 时还需要 `gh`，并在需要时运行 `gh auth login`。仅使用 gopls 时可省去 Node.js 和 npm。

选择一处存放 DevKit、公共源码和分析工具的目录。这里以当前用户目录下的 `xray-dev` 为例。已有 DevKit 副本时，可直接进入其中包含 `devkit.py` 的目录。也可以下载 ZIP，完整解压后进入该目录。

```powershell
$root = Join-Path $env:USERPROFILE 'xray-dev'
$kit = Join-Path $root 'xray-core-devkit'
$tools = Join-Path $root 'analysis-tools'
New-Item -ItemType Directory -Force -Path $root | Out-Null
git clone https://github.com/svlavr/xray-core-devkit.git $kit
Set-Location -LiteralPath $kit
python -B devkit.py verify
python -B .agents/scripts/dependencies.py install --tools $tools
python -B .agents/scripts/workspace.py setup --analysis-tools $tools --chat-language zh-CN
python -B .agents/scripts/workspace.py verify
```

`verify` 检查当前 DevKit 的文件清单。依赖安装使用随附锁定版本，基础配置安装 Go 语言服务 gopls。`setup` 把工具路径和 Codex 会话设置写入 DevKit 的本地配置。`workspace.py verify` 检查配置与目录是否匹配。若已有分析工具目录，可先运行 `python -B .agents/scripts/dependencies.py status --tools $tools` 检查其中的 gopls。 [完整依赖说明（英文）](../DEPENDENCIES.md)

## 本地配置放在哪里

- DevKit 根目录包含 `devkit.py`、技能和角色定义。生成的 `.codex/config.toml` 与 `.local/workspace/context.json` 也在这里。可通过 `setup` 指定分析工具目录，通过 `language` 调整回复语言。
- 分析工具目录由 `--tools` 选择，存放已安装的二进制文件、附加工具及缓存。可以为多个 Xray-core 工作副本共用这个目录。
- 源码工作树由 `--source` 选择，存放当前任务的代码和分支。查看 `--source-info` 的工作树与提交，确认它与本次任务一致。使用自己的 Codex 账号和权限。

如果 `setup` 报告已有手工配置，先保存并核对该配置，再决定如何迁移。运行 `workspace.py verify` 可诊断当前配置。 [配置说明（英文）](../CONFIGURATION.md)

## 设置会话语言

`--chat-language zh-CN` 将协调者在对话中的回复设为简体中文。项目工作文档默认使用英文；如需其他语言的交付文档，请在任务中明确说明。也可以选择 `auto` 跟随会话语言，或使用 `en`、`ru`。第一次交互式配置时，如果省略该参数，安装程序会询问你希望使用哪种语言。首次非交互式配置默认使用 `auto`，后续配置会保留当前选项。代理任务、项目工作记录和提交说明使用英文。

查看和切换当前选项可以直接运行以下命令。更改后打开新会话，即可应用新语言。

```powershell
python -B .agents/scripts/workspace.py language
python -B .agents/scripts/workspace.py language --set zh-CN
```

## 审查一个公开 PR

在上面的 PowerShell 窗口中，从 DevKit 目录运行命令。将上游仓库保存在一个公共源码副本中，再为每个 PR 建立独立的工作树。示例使用了已公开的 Xray-core PR #7364。 [PR #7364](https://github.com/XTLS/Xray-core/pull/7364)

```powershell
$repository = Join-Path $root 'Xray-core'
git clone https://github.com/XTLS/Xray-core.git $repository
if ($LASTEXITCODE -ne 0) { throw '克隆上游仓库失败' }

$pr = 7364
$target = Join-Path $root "xray-pr-$pr"
$observed = gh api "repos/XTLS/Xray-core/pulls/$pr" --jq .head.sha
if ($LASTEXITCODE -ne 0 -or $observed -notmatch '^[0-9a-f]{40}$') {
    throw '无法确认 GitHub 返回的 PR 提交'
}

git -C $repository fetch --no-tags https://github.com/XTLS/Xray-core.git "refs/pull/$pr/head"
if ($LASTEXITCODE -ne 0) { throw '拉取 PR 失败' }
$fetched = git -C $repository rev-parse FETCH_HEAD
if ($LASTEXITCODE -ne 0) { throw '无法读取刚拉取的提交' }

python -B .agents/scripts/source_worktree.py --repo $repository --target $target --branch "codex/review-$pr" --start $fetched --expect $observed
if ($LASTEXITCODE -ne 0) { throw '创建 PR 工作树失败' }
python -B .agents/scripts/session.py --source $target --source-info
```

`--repo` 指定 Git 仓库。`--expect` 指定 GitHub 返回的完整提交 SHA。如果 PR 在查询和拉取之间更新，脚本会在创建工作树前拒绝继续。重新查询并核对新提交后再运行。开始审查前，检查 `--source-info` 输出中的源码目录、分支、提交和 MCP 参数。也可直接核对工作树的 Git 状态。

```powershell
git -C $target status --short --branch
git -C $target rev-parse HEAD
python -B .agents/scripts/session.py --source $target --
```

向 Codex 提供目标、可修改的文件范围和希望得到的检查结果。例如，请代理检查这个 PR 如何使用 `transport.Link`，列出实际调用路径和可验证的测试建议。仅审查时，明确要求只读。启动完成后，可请代理调用 `go_workspace` 并确认报告里的路径就是刚选定的工作树。 [源码分析说明（英文）](../ANALYSIS.md)

在 DevKit 目录中，也可以直接查询 Go 符号。分析工具从 `--root` 指定的工作树读取源码。

```powershell
python -B .agents/scripts/xray_analysis.py symbol --root $target --profile windows --file transport/link.go --symbol Link
```

需要运行 Go 测试时，也应使用所选工作树。例如，这条命令在当前 PR 中检查 `transport` 包，并给测试和子进程执行分别设置时间限制。按任务更换测试范围。

```powershell
python -B .agents/scripts/resource_guard.py --cwd $target --timeout 120 -- go test -timeout 90s ./transport
```

## 换到另一个 PR

继续使用同一套工具和同一个上游 Git 仓库。为 PR #6877 指定另一个目录和分支名，结束第一场会话后再打开新会话。已有未提交改动的第一棵工作树可以继续保留。 [PR #6877](https://github.com/XTLS/Xray-core/pull/6877)

```powershell
$pr = 6877
$second = Join-Path $root "xray-pr-$pr"
$observed = gh api "repos/XTLS/Xray-core/pulls/$pr" --jq .head.sha
if ($LASTEXITCODE -ne 0 -or $observed -notmatch '^[0-9a-f]{40}$') {
    throw '无法确认第二个 PR 的提交'
}

git -C $repository fetch --no-tags https://github.com/XTLS/Xray-core.git "refs/pull/$pr/head"
if ($LASTEXITCODE -ne 0) { throw '拉取第二个 PR 失败' }
$fetched = git -C $repository rev-parse FETCH_HEAD
if ($LASTEXITCODE -ne 0) { throw '无法读取刚拉取的提交' }

python -B .agents/scripts/source_worktree.py --repo $repository --target $second --branch "codex/review-$pr" --start $fetched --expect $observed
if ($LASTEXITCODE -ne 0) { throw '创建第二个 PR 工作树失败' }
python -B .agents/scripts/session.py --source $second --source-info
python -B .agents/scripts/session.py --source $second --
```

如需重新打开已有工作树，直接用它的路径运行 `session.py --source <工作树路径>`。同一个分支仍在另一处检出时，先使用现有工作树，或为新任务选择另一个分支和目录。

## 使用自己的 Xray fork

已有 fork 的本地副本时，可直接把其绝对路径交给 `session.py --source`。工作副本须为 Xray-core 的 Git 根目录，`go.mod` 的模块名应为 `github.com/xtls/xray-core`。

下面的例子从 fork 中一个明确选择的远程分支开始工作。运行后输入你自己的克隆地址和已有分支名。

```powershell
$forkUrl = Read-Host '你的 Xray fork 的 Git 克隆地址'
$forkBranch = Read-Host '作为起点的远程分支名'
$fork = Join-Path $root 'my-xray-fork'
$forkTarget = Join-Path $root 'my-xray-change'
$remoteRef = "refs/heads/$forkBranch"
$observed = git ls-remote --exit-code $forkUrl $remoteRef
if ($LASTEXITCODE -ne 0 -or @($observed).Count -ne 1) {
    throw '无法确认所选 fork 分支'
}
$expected = ($observed -split '\s+')[0]

git clone $forkUrl $fork
if ($LASTEXITCODE -ne 0) { throw '克隆 fork 失败' }
git -C $fork fetch --no-tags $forkUrl $remoteRef
if ($LASTEXITCODE -ne 0) { throw '拉取 fork 分支失败' }
$fetched = git -C $fork rev-parse FETCH_HEAD
if ($LASTEXITCODE -ne 0) { throw '无法读取刚拉取的提交' }

python -B .agents/scripts/source_worktree.py --repo $fork --target $forkTarget --branch 'codex/my-xray-change' --start $fetched --expect $expected
if ($LASTEXITCODE -ne 0) { throw '创建 fork 工作树失败' }
python -B .agents/scripts/session.py --source $forkTarget --source-info
python -B .agents/scripts/session.py --source $forkTarget --
```

对公开 PR 使用公共源码副本，对 fork 的任务使用明确选择的 fork。DevKit 负责传递所选目录和提交。提交、推送、开 PR 和发表评论的操作由仓库所有者按任务授权。

## 选择技能、代理和工具

DevKit 提供 24 项技能和 21 种代理角色。让主协调代理按任务选择所需能力。例如，请它先定位协议相关调用方，再实现有明确写入范围的改动，最后请独立代理审查行为和测试证据。RPRX 与 Fangliding 专项角色依据可追溯的公开讨论和改动记录审查兼容性、实现边界与迁移方案。 [角色与技能目录（英文）](../README.md)

```powershell
python -B .agents/scripts/session.py --list-roles
python -B .agents/scripts/session.py --source $target --role mu_rprx_reviewer --exec --json "只读审查指定 Xray 源码。列出受影响的调用方和需要补做的验证。"
```

普通任务的参考模型为 Sol 6.2 High。范围明确的代码探索可选 Luna High，符合条件的窄任务有 Terra 预设。遇到常规分析无法回答的具体技术问题时，可使用 Astra 6.2 High 专项角色。主会话模型由你选择。默认最多配置 23 个原生子代理槽位，实际可用数量取决于客户端和账号。以本次任务涉及的模块和可独立验证的结果为准安排并行工作。 [模型分配（英文）](../MODEL_ROUTING.md)

如果账号可用模型与默认配置不同，可以用 `--worker-model` 设置普通岗位、用 `--explore-model` 设置窄范围代码探索岗位、用 `--deep-model` 设置深入审查岗位。输入当前账号可用的准确模型 ID。省略某项可保留其现有设置，将该项设为 `default` 可恢复随包提供的模型。

```powershell
$workerModel = Read-Host 'Codex 账号可用的普通代理模型 ID'
python -B .agents/scripts/workspace.py setup --analysis-tools $tools --worker-model $workerModel
python -B .agents/scripts/session.py --source $target --source-info
```

在 `--source-info` 的 `worker_models` 字段核对配置，然后启动新会话。原生子代理与直接启动的角色都会读取这些设置。显式选择的 Terra 预设与可选的外部执行器使用各自的模型配置。自定义角色模型时使用 Codex 的标准上下文预算。 [配置说明（英文）](../CONFIGURATION.md)

安装基础 gopls 后，可用同一个工具目录增加其他能力。npm 工具需要 Node.js 和 npm。GitNexus 适用非商业许可，使用前请查看对应条款。

```powershell
python -B .agents/scripts/dependencies.py install --tools $tools --with repomix --with gitnexus
python -B .agents/scripts/workspace.py setup --analysis-tools $tools
python -B .agents/scripts/workspace.py verify
```

依赖或配置改动后，启动新会话，使新进程读取更新的工具配置。常用分析方式如下。

- **gopls** 查询符号定义、引用位置和文件上下文。针对正在修改的工作树，先核对 `go_workspace` 再使用结果。
- **GitNexus** 提供索引图。打开图分析前，核对图与所选源码版本是否一致。返回 `PREPARING` 后，保留查询票据并按工具提示继续，待图可用后再采信结果。
- **Repomix** 汇集选定目录中的文件上下文。确认沙箱目录与本次 `--source` 一致，并缩小包含文件范围。
- **Android** 是单独的分析和验证目标。Windows 上的 Go 分析只能提供其对应构建配置下的证据。发布 Android 产物时，按照任务要求另行验证目标 ABI、装载和设备行为。
- **Gas City 外部执行器** 适合需要独立工作环境或长时间执行的任务。使用自己配置的 WSL/Linux 环境和任务队列。常规本地开发只需要 Codex 和所选分析工具。 [外部执行器说明（英文）](../ORCHESTRATION.md)

更多工具安装与使用范围见依赖及许可说明。 [依赖（英文）](../DEPENDENCIES.md) · [第三方许可（英文）](../../THIRD_PARTY_NOTICES.md)

### 审查示例

如果 DNS 服务器选择、缓存策略或 Lua 脚本会改变路由或出站行为，协调者可在设计阶段使用 [Meow 技能](../../.agents/skills/xray-meow-review/SKILL.md)。需要独立审查时，在现有 `mu_protocol_reviewer` 的任务中指定 `"skills": ["xray-meow-review"]`。只涉及报文格式的审查仍使用常规的协议兼容性指导。

- **RPRX。** 将已有的读写端交给 `DispatchLink` 时，检查两端分别由谁管理，并检查带超时的读取是否引入延迟。后续提交修正了读取延迟。 [技能](../../.agents/skills/xray-rprx-review/SKILL.md) · [原始讨论](https://github.com/XTLS/Xray-core/pull/7364#issuecomment-7147386144) · [Go 改动](https://github.com/XTLS/Xray-core/commit/56a45ad57893919bd43d7e764ab32bc5b1fb0c1e) · [延迟修复](https://github.com/XTLS/Xray-core/commit/fd54b10d976dffa184d978d37989eb5120b473f2)
- **Fangliding。** 在 Loopback 中追踪已有的 `Link`，并检查新路由的入口标签是否影响其他并行的数据流。 [技能](../../.agents/skills/xray-fangliding-review/SKILL.md) · [Go 改动](https://github.com/XTLS/Xray-core/commit/d57adc6d6ad8634ccd3d99549aba29d83e7fa3e1)

## 从 1.x 迁移

先在独立目录安装并验证新版 DevKit，结束使用旧版配置的会话。然后以旧版安装时的 Xray 源码目录为目标，预览要清理的文件。

```powershell
$legacy = Read-Host '旧版 DevKit 安装过的 Xray 工作副本的绝对路径'
python -B devkit.py migrate --target $legacy --dry-run
```

仔细核对迁移结果中可移除和会保留的路径，同意清单后再执行。

```powershell
python -B devkit.py migrate --target $legacy --apply
python -B .agents/scripts/session.py --source $legacy --source-info
```

迁移读取 1.x 安装记录 `.local/workspace/devkit-install.json`。文件路径和规范化内容哈希必须同时匹配安装记录与某个已发布的 1.x 清单，文件才会纳入清理范围。保留你修改过的文件、个人内容和 Git 已追踪的文件。原 `.gitignore` 规则继续保护本地记录和设置。报告会单列旧版生成的会话配置，便于先审查再处理。缺少有效安装记录时，可以直接开始使用独立版，并手动核对旧文件。如果迁移中断，可重新预览并在工作副本空闲时继续执行。以后更新 DevKit 时，在独立的 DevKit 目录更新工具代码，再验证并执行 `setup`。 [迁移细节（英文）](../MIGRATION.md) · [旧版安装说明](https://github.com/svlavr/xray-core-devkit/blob/62b0f676a565210999b8ecfc2de39aef3dacc71f/docs/INSTALLATION.md)

## 常见问题

- **无法验证包内容。** 检查当前目录是否包含 `devkit.py`，以及 ZIP 是否完整解压，包括 `.agents` 和 `.codex` 等目录。从同一个版本重新下载后再验证。
- **源码根目录或提交不匹配。** 运行 `git -C $target rev-parse --show-toplevel` 和 `git -C $target rev-parse HEAD`，用返回的工作树根目录重新绑定。若远程分支更新，重新查询目标提交并拉取。
- **启动成功但 Go 查询不可用。** 检查 `dependencies.py status --tools $tools`，再确认生成的 MCP 配置选择了该工具目录，且 `go_workspace` 指向目标工作树。变更工具目录后需重跑 `setup` 并启动新会话。
- **角色模型不可用。** 核对自己的 Codex 登录状态和模型权限，然后参考模型设置说明。一次角色任务是否启动、是否取到了有效结果，以本次运行的实际结果为准。 [配置说明（英文）](../CONFIGURATION.md)
- **索引正在生成或版本落后。** 使用对应查询票据查看进度。正在修改的工作树可先用实时 gopls 检查，待索引覆盖所需提交后再用图。
- **GitNexus 原生 CSV 导入报错。** 在路径较长且含有非 ASCII 字符的 Windows 环境中，可将分析工具安装在较短的 ASCII 路径（例如 `D:/Tools/xray`），然后重新运行 `setup` 并重建索引。DevKit 可以在该路径中存放临时文件，Xray 源码目录无需迁移。也可继续使用 gopls 检查源码。 [分析说明（英文）](../ANALYSIS.md)
- **迁移提示文件有改动。** 保留提示中的文件并查看差异。根据文件所属仓库和你的配置决定是否继续使用它，再从新 DevKit 打开源码。 [迁移细节（英文）](../MIGRATION.md)

## 架构方向与外部工作进程

协调者在任务开始时应用 [Core 架构方向指引](../../.agents/skills/xray-upstream-direction/SKILL.md)，将适用的决定传给实施者，并在最终审查时核对结果。如需独立评估方案，`mu_design_critic` 会直接收到该指引。新安装的可选 WSL 工作进程默认使用 Codex 0.172.0 和 Dolt 2.7.7。若现有环境仍使用完整的旧版组合，请在操作名之前指定 `orchestration.py --runtime-set previous`。[版本和命令示例](../ORCHESTRATION.md)
