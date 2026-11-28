# Structural search, reachability, and graph operations

Use the relevant section for the selected checkout and claim. The fast
symbol path and result checks are in [the analysis entry point](../SKILL.md).

## Structural search

Consult the dependency lock for the qualified ast-grep version. Provisioning places its Windows binary
at `<analysis-tools-root>/bin/ast-grep.exe`; confirm that installation before use.
Use read-only `run`, `scan` and `outline`; validate a query on a known positive
case before treating zero matches as evidence. No rewrites are implied.
The PowerShell examples use an illustrative tools root: replace its value with
the installed host context's actual `analysis_tools` path. `&` invokes the
executable at the constructed, quoted path.

```powershell
$analysisTools = 'D:/Tools/xray-analysis'
& "$analysisTools/bin/ast-grep.exe" run --lang Go --pattern 'transport.Link { $$$FIELDS }' --json=compact app/dispatcher/default.go
& "$analysisTools/bin/ast-grep.exe" run --lang Go --pattern '$LINK.Reader = $VALUE' --json=compact app/dispatcher/default.go
```

These identify syntax, not symbol identity: aliases, other types named Link,
embedded fields and other assignment forms require separate checks. Go call
patterns may need an enclosing function context to parse as calls. `outline`
is alpha and has no type/reference/call resolution; Go methods stay at file
level. Do not replace semantic references or ordinary text searches with it.

## Reachability

The dependency lock records the selected deadcode and Go toolchain.
Provisioning places the Windows binary at
`<analysis-tools-root>/bin/deadcode.exe`; a lock entry alone does not prove it is
installed or that an existing executable was built with that toolchain.

Run it only when reachability is the question. Prefer a clean committed source
snapshot outside the checkout for whole-program scans. State GOOS, GOARCH,
CGO, tags, package roots, test-root inclusion and generated-report policy.
Use bounded time/memory and keep cache-heavy executions serialized.

```powershell
$analysisTools = 'D:/Tools/xray-analysis'
& "$analysisTools/bin/deadcode.exe" -json ./main
& "$analysisTools/bin/deadcode.exe" -test -json ./...
& "$analysisTools/bin/deadcode.exe" -json -whylive=github.com/xtls/xray-core/core.New ./main
```

The binary uses RTA; VTA is not a deadcode mode. `-whylive` shows one preferred
path, not every caller. Generated functions and marker methods are excluded
from the report by default, although generated code participates in analysis.

A CLI/test-root result does not include external application or binding consumers.
For exposed APIs, mark external-consumer coverage unknown until the accepted
contract and exact reachable consumers are checked. Assembly, go:linkname,
plugins/foreign calls, other builds and interface obligations need separate
source review. Even an intersection of platform reports is not deletion proof.

## Freshness and result contract

Graph snapshots are supplementary. Each cache is keyed by the selected source
checkout. Its manifest records HEAD, a source fingerprint, excluded paths and coverage.
If GitNexus was configured, use `python .agents/scripts/xray_analysis.py
graph-status --root D:/Work/Xray-pr` when the task needs graph evidence. A cold semantic MCP call starts or joins an owned preparation and returns
`PREPARING` with a ticket retaining its exact original tool and arguments. Call
`graph_wait(ticket=..., timeout_seconds=30)` repeatedly until it returns the actual
original query result or a concrete failure. Pending preparation is not a semantic
answer or a reason to abandon the map. Completed/terminal ticket responses are
cached and may be evicted at the bounded capacity; retained results remain
retrievable after a later preparation and carry explicit historical ticket
metadata. Each wait is bounded independently; the
preparation has a separate hard budget (default 900 seconds, maximum 1200).
`graph_prepare(timeout_seconds=..., force=false)` explicitly starts/joins preparation;
`graph_status` reports validated readiness plus owner phase, elapsed time and log.
`graph_cancel(preparation_id=...)` cancels only this frontend's exact preparation;
cancelling a wait leaves preparation running. Another frontend joins the existing
checkout lease and observes its owner. Owner shutdown cancels its analyzer; a
joining frontend can recover the lease without publishing incomplete output.
Analyzer launches
publish a durable nonce/birth-bound custody claim before spawning; the next owner
fences delayed launches and verifies the exact old tree is gone before admission.
This closes the frontend-death gap between lease release and descendant cleanup.
`list_repos` is cheap inventory and never prepares or validates semantic freshness.
No startup refresh is performed.

CLI preparation streams phase/elapsed updates to stderr and analyzer output to the
reported log while it runs: `python .agents/scripts/xray_analysis.py graph-refresh
--root D:/Work/Xray-pr --prepare-seconds 900`. A failed source/analyzer identity is latched to prevent
identical automatic cold retries. Inspect its failure/log, then deliberately use
`graph_prepare(force=true)` or CLI `graph-refresh --root D:/Work/Xray-pr --force` after correcting the
cause. Force rebuilds a current index too; concurrent callers coalesce at the
same lease. The previous immutable manifest remains intact if a new build fails.
Manifests bind export policy/schema, installed GitNexus version/build, lockfile,
and selected tree-sitter/Ladybug runtime artifacts. Their cached file signatures
track ordinary installed updates; this is not attestation of every dependency or
protection against byte changes preserving file metadata. Reconnect a fresh
frontend after changing launcher code. Completed generations reuse their backend.
Dirty source uses live gopls/AST; a committed graph must not answer as current.
Missing cache storage, new uncovered Go roots and go.work workspaces also prevent
a current graph claim. Multi-module graph coverage requires a named scope update;
use live semantic evidence in the meantime.
Equal source bytes permit reuse across a documentation-only HEAD change, with
both source HEAD and current validated HEAD visible. Old experimental snapshots
remain historical and are not the active project index.
Generic graphs may misbind platform-specific calls; inspect the selected build.
A graph's `exact` label is not a complete reference inventory.
