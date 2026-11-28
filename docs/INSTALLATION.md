# Install once and review two pull requests

[English](INSTALLATION.md) · [Русский](ru/GUIDE.md) · [简体中文](zh-CN/GUIDE.md)

The examples use Windows PowerShell, Python 3.11 or newer, Git, Go, and a compatible Codex CLI with your own sign-in and model access. The Go toolchain must satisfy the selected Xray revision and the gopls dependency. Windows is the primary setup documented here. See the separate configuration for external Linux/WSL workers. [Dependencies](DEPENDENCIES.md) · [External workers](ORCHESTRATION.md)

## 1. Set up the DevKit

Keep the DevKit, analysis tools and Xray source in separate directories. The examples use sibling directories under a new `xray-work` folder. If you downloaded the ZIP, extract it there and set `$kit` to the extracted directory containing `devkit.py`.

```powershell
$work = Join-Path (Get-Location).Path 'xray-work'
New-Item -ItemType Directory -Path $work
$kit = Join-Path $work 'xray-core-devkit'
$tools = Join-Path $work 'analysis-tools'
git clone https://github.com/svlavr/xray-core-devkit.git $kit
if ($LASTEXITCODE -ne 0) { throw 'DevKit clone failed' }
Set-Location $kit

python -B devkit.py verify
if ($LASTEXITCODE -ne 0) { throw 'DevKit verification failed' }
python -B .agents/scripts/dependencies.py install --tools $tools
if ($LASTEXITCODE -ne 0) { throw 'Go analyzer installation failed' }
python -B .agents/scripts/workspace.py setup --analysis-tools $tools --chat-language en
if ($LASTEXITCODE -ne 0) { throw 'DevKit setup failed' }
```

Use `auto`, `en`, `ru`, or `zh-CN` for the coordinator’s chat language. You can change it with `workspace.py language --set ru` and open a fresh session. This setup installs gopls. Add Node-based tools with `--with repomix` or `--with gitnexus` when needed, and run the same workspace setup command after changing the selection. Review GitNexus's noncommercial terms before selecting it. [Optional tools](DEPENDENCIES.md) · [Third-party notices](../THIRD_PARTY_NOTICES.md)

## 2. Select the exact source revision

Clone Xray once. Use an existing Xray repository instead by setting `$repository` to its top-level directory. The review function reads the public PR ref advertised by GitHub and compares it with the fetched commit before creating a local worktree. The two example PRs concern VLESS Multiplex and gRPC redial. [PR #7364](https://github.com/XTLS/Xray-core/pull/7364) · [PR #6877](https://github.com/XTLS/Xray-core/pull/6877)

```powershell
$repository = Join-Path $work 'Xray-core'
git clone https://github.com/XTLS/Xray-core.git $repository
if ($LASTEXITCODE -ne 0) { throw 'Xray checkout failed' }

function New-XrayReview([int]$number) {
    $upstream = 'https://github.com/XTLS/Xray-core.git'
    $prRef = "refs/pull/$number/head"
    $advertised = git ls-remote --exit-code $upstream $prRef
    if ($LASTEXITCODE -ne 0) { throw "Could not read the public ref for PR #$number" }
    $observed = ($advertised -split '\s+')[0]
    if ($observed -notmatch '^[0-9a-f]{40}$') {
        throw "Could not resolve the head of PR #$number"
    }

    git -C $repository fetch --no-tags $upstream $prRef
    if ($LASTEXITCODE -ne 0) { throw 'PR fetch failed' }
    $fetched = git -C $repository rev-parse --verify FETCH_HEAD
    if ($LASTEXITCODE -ne 0) { throw 'Could not resolve fetched commit' }

    $target = Join-Path $work "xray-pr-$number"
    python -B .agents/scripts/source_worktree.py --repo $repository --target $target --branch "codex/review-$number" --start $fetched --expect $observed | Out-Host
    if ($LASTEXITCODE -ne 0) { throw 'Worktree creation failed' }
    return $target
}

$first = New-XrayReview 7364
python -B .agents/scripts/session.py --source $first --source-info
```

Check `source`, `head`, `branch` and the Go MCP root in the result. If `--expect` reports a mismatch, repeat the GitHub observation and fetch. Keep an existing worktree for subsequent work by passing its path directly to `--source`. Creating a new worktree requires a new destination path and branch name.

For a branch on a fork you own, set `--repo` to its checkout and obtain the expected commit from that fork's selected branch. If the chosen branch is already checked out, bind that checkout directly. Keep the source URL, branch or PR number, and exact commit in the review record.

## 3. Ask for a source review

Use one direct Go query before the first session. The example resolves the shared `Link` type in the selected checkout.

```powershell
python -B .agents/scripts/xray_analysis.py symbol --root $first --profile windows --file transport/link.go --symbol Link
python -B .agents/scripts/session.py --source $first --
```

In Codex, give the reviewer a concrete task.

> Review PR #7364 in the assigned source checkout. Report its root and commit,
> check `go_workspace`, and use the PR's Files changed view to identify a
> changed VLESS Multiplex caller. Follow that caller in the local checkout.
> Explain who owns the data link and point to a focused test. Read-only.

Compare the paths returned by gopls with `$first`. For an exact PR diff,
use the recorded PR comparison or the GitHub Files changed view. The current
upstream branch may already contain a merged PR. The toolkit is discovered
from the DevKit folder. Source reads, patches, Git commands and Go tests
use the assigned worktree. [PR #7364 files](https://github.com/XTLS/Xray-core/pull/7364/files)

You can invoke a named profile directly for a bounded assignment. Its configured model must be available to your account.

```powershell
python -B .agents/scripts/session.py --source $first --role mu_rprx_reviewer --exec --json "Confirm the assigned Xray root and review the PR's changed link ownership. Read-only."
```

A named profile launch through the CLI and a native child launch inside a Codex session are separate execution paths. Both use the chosen source for their assignment.

## 4. Switch to the second task

Close the first Codex session and start another with the same DevKit.

```powershell
$second = New-XrayReview 6877
python -B .agents/scripts/session.py --source $second --source-info
python -B .agents/scripts/xray_analysis.py symbol --root $second --profile windows --file transport/link.go --symbol Link
python -B .agents/scripts/session.py --source $second --
```

Compare roots and commits in the two source receipts and Go query results. To inspect where source edits landed, run `git -C $first status --short` and `git -C $second status --short` separately. The DevKit is reusable across both sessions from the same directory.

## Troubleshooting and updates

- **Missing or wrong source.** Pass the top-level path of the intended Xray Git checkout to `--source` and `--root`. It must have the `github.com/xtls/xray-core` Go module. Review the printed commit before continuing.
- **gopls fails.** Use `dependencies.py status --tools $tools`, then `workspace.py verify` and the one-shot symbol query. Check the selected Go toolchain, package build profile and whether the dependency cache can be populated. [Analysis guide](ANALYSIS.md)
- **Codex reports model or access errors.** Check your Codex sign-in, model availability and project trust. Keep the ordinary model available for the session and select compatible specialist profiles when the account supports them. [Configuration](CONFIGURATION.md) · [Model routing](MODEL_ROUTING.md)
- **Optional analyzer unavailable.** Add it with the documented dependency flag, rerun setup and start a fresh session. Live gopls is the normal route for a dirty tree. [Dependencies](DEPENDENCIES.md)
- **Updating the toolkit.** Update the DevKit checkout or unpack the next ZIP into a separate directory, verify the exact package and run setup for that copy. For an older per-checkout installation, follow the migration guide before removing previously managed files. [Migration](MIGRATION.md)

Go tests, builds and public export require the task's usual authorization and specific acceptance. [Project scope](PROJECT_SCOPE.md)
