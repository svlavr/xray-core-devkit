# Go and source analysis

Run DevKit launchers from the directory containing `devkit.py`. Pass the
selected Xray Git checkout as `--root $target`. For source commands such as
`go test`, use that checkout as the working directory. Begin with the first
setup and select only the analysis needed for the change. [Installation](INSTALLATION.md)

## Read the actual Go workspace

```powershell
python -B .agents/scripts/xray_analysis.py status --root $target --profile windows
python -B .agents/scripts/xray_analysis.py packages --root $target --profile windows --package github.com/xtls/xray-core/transport
python -B .agents/scripts/xray_analysis.py symbol --root $target --profile windows --file transport/link.go --symbol Link
```

Use a qualified name for method lookups, for example `Dispatcher.DispatchLink`
in `features/routing/dispatcher.go` when that declaration exists at the
assigned revision. Check the source root, build profile and exact references
in the resulting inspection. A JSON-RPC error or an MCP result marked
`isError` is a failed lookup. Inspect the raw results when no consistent
result is recorded.

The symbol inspection uses gopls. Installing ast-grep adds a syntax outline.
A package map reports imports separately for production and tests. It does
not establish actual calls to a particular symbol. Choose a build profile
and actual required tags before relying on either. The supplied profiles
select Windows/amd64, Linux/amd64 or Android/arm64, with CGO disabled and
`GOWORK=off`. Android here is an analysis target.

A bound Codex session supplies project MCP entries. The equivalent standalone
Go server invocation is:

```powershell
python -B .agents/scripts/xray_mcp.py gopls --root $target --profile windows
```

That invocation serves MCP over stdio. In the session, run `go_workspace` and
verify the selected source, then choose `go_search`, `go_file_context`,
`go_package_api`, `go_symbol_references` or `go_diagnostics`. Use the
workspace response and the actual call result as evidence of tool access.
[Configuration](CONFIGURATION.md#start-a-session-for-a-branch-or-pr)

The bundled symbol helper writes raw responses, source/build metadata and a
summary. Compare the recorded checkout and SHA or dirty-source fingerprint
with the task inputs. A source change during a lookup calls for a repeat.
Configured paths and registry metadata alone establish only intended binding.

## Optional graph and text analysis

Install GitNexus or Repomix explicitly, then rerun setup and reopen the
session. GitNexus has separate noncommercial license terms. [Dependencies](DEPENDENCIES.md) · [Third-party notices](../THIRD_PARTY_NOTICES.md)

```powershell
python -B .agents/scripts/xray_analysis.py graph-status --root $target
python -B .agents/scripts/xray_analysis.py graph-refresh --root $target
```

On Windows, GitNexus 1.6.12 uses native CSV import. The launcher chooses the shorter ASCII scratch path available under the DevKit or the tools directory. If the native importer reports a path error, select a short tools path such as `D:/Tools/xray` and repeat setup. The Xray checkout itself can keep its Unicode path.

Run graph refresh for the chosen committed source when the graph contributes
to the task. A cold MCP graph query can return `PREPARING` and a ticket.
Pass that ticket to `graph_wait`. Keep waiting on the same ticket while it
reports `PREPARING`. When ready, it returns the original query result.
Check the returned root, source revision, index identity and semantic
coverage. A dirty checkout needs live analysis, because the
committed graph does not cover changed or untracked code. Use gopls and
source reads to resolve interface dispatch, callbacks and runtime selection. For
a narrow graph lookup, give `context` the symbol and file path. Leave
`include_content` off when the symbol and its relations answer the question.

Repomix uses the selected checkout as its sandbox root. In `pack_codebase`,
set `directory` to `.` and use an `includePatterns` filter such as
`features/routing/dispatcher.go`. Review the pack metrics before reading. Use
`grep_repomix_output` or a line range in `read_repomix_output` when only part of
the result is relevant. Check the returned source paths. Keep credentials,
captures and raw logs out of requested bundles and use public services for
public queries.

## Validate and retain evidence

For tests, set the Xray checkout as the working directory for the bounded
command. This example exercises a small native package.

```powershell
python -B .agents/scripts/resource_guard.py --cwd $target --timeout 120 -- go test ./common/buf
```

The runner owns the command's process tree and scratch directories. Keep
durable reports and build outputs outside scratch. State the root, commit or
dirty fingerprint, command and tool profile when reporting tests. Source
references and builds each have their own evidentiary limit. [Workflow](WORKFLOW.md)
