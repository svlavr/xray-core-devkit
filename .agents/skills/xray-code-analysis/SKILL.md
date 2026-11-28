---
name: xray-code-analysis
description: Trace Go symbols, callers and reachable owners in the selected Xray checkout. Use live compiler-aware evidence for shared APIs, relocation and removal decisions.
---

# Answer the exact Go question

Pin the source root, ref or dirty state, and active build path. Select the
smallest method that can decide the claim:

- File/name lookup starts with source search. Symbol identity, concrete callers
  and implementation boundaries need live gopls. Verify `go_workspace` points
  to the selected checkout before accepting MCP results. Supply the actual
  profile, tags and CGO conditions when they affect the answer.
- Package/import boundaries use `xray_analysis.py packages`. A structural
  shape or a whole-program reachability claim uses only the selected
  [ast-grep or deadcode procedure](references/structural-reachability-and-graph.md).
- Use Repomix for a bounded handoff if repeated reads cost more. Supply an
  include list in the selected local workspace. A text bundle cannot resolve
  Go symbol identity, interface obligations or build reachability.
- Use public docs/search for a material API, version or integration fact.
  Verify exact versions in primary source and submit only public identifiers.

## Example on the selected checkout

From the toolkit root, resolve `Dispatcher.DispatchLink` before claiming
that a wrapper or copy loop can be removed. A search for the method name finds
candidates. Inspect semantic references and the real sender/reader owners
through the implementation and its active callers. A returned line alone
cannot tell whether the path owns completion or must wake blocked I/O.

```powershell
$xrayRoot = 'D:/Work/Xray-pr'
python -B .agents/scripts/xray_analysis.py symbol --root $xrayRoot --file features/routing/dispatcher.go --symbol Dispatcher.DispatchLink --profile windows
```

Bind a branch session with `session.py --source <checkout>`. A tool already
registered in another project cannot change root through an input file
argument. Check the workspace, returned file paths, commit/build and saved
source fingerprint or dirty coverage. `SOURCE_CHANGED`, MCP `error` or
`result.isError` means that result cannot prove the claim. The adapter reports
its actual gopls version and normalizes supported reference locations.
Diagnostics use zero-based protocol coordinates. The configured Windows and
Android profiles use CGO=0 and no extra tags by default. A checkout-bound
gopls process can still read dependencies beyond that root. Choose the
qualified native gopls CLI or LSP when the MCP subset lacks a needed query.

The standalone analysis and MCP launchers use the configured tools on the
selected source checkout. Pass `--root` to a separate gopls or GitNexus process.
Enable optional graph or package tools only when the evidence needs them.

## Map freshness and removals

Use a graph only when it answers a named follow-up. A cold semantic query
returns `PREPARING` with a ticket for the exact query. Wait with `graph_wait`
until the original result or concrete failure arrives. Check source and
analyzer provenance before drawing a conclusion. See [map recovery and custody](references/structural-reachability-and-graph.md)
when it stalls or fails. A dirty tree uses live gopls/source discovery.
A committed graph can be a lead and its coverage may miss a selected caller.

For moves/removals, state the actual responsibility and every relevant owner
and consumer, including external/foreign, generated, build-tag and interface
boundaries where the accepted contract needs them. Preserve uncertainty for
unobserved roots. Use a matching consumer check before recommending removal.
Return evidence, coverage and a deciding next check for an unresolved claim.
Implementation and publication require the project's selected authority.
