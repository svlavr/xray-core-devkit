# Analysis dependencies

Select a writable tools directory outside the Xray source trees. Run the following commands from the DevKit directory. The Windows examples use PowerShell and a tools directory at `D:/Tools/xray-analysis`.

## Go analysis

Install Go and put it on PATH. The locked gopls version needs Go 1.27 or later. Go can fetch a suitable toolchain automatically if its toolchain policy permits downloads. Node and npm are optional for this step.

```powershell
python .agents/scripts/dependencies.py install --tools D:/Tools/xray-analysis
python .agents/scripts/dependencies.py status --tools D:/Tools/xray-analysis
```

The default selection installs gopls. `status` checks the selected binaries' compiled Go module identity and version. A `READY` result confirms that the selected files match the recorded checks. An `INCOMPLETE` result exits with code 1 and shows which selection failed. Use the same selection for `install` and `status`. A compatible tools directory from an earlier DevKit works with the current setup. Setup and individual MCP calls verify their own results.

## Optional analysis tools

Choose any combination by repeating `--with`.

- `deadcode` finds unreachable functions in the selected Go build. Go provisions it.
- `repomix` provides MCP tools for packing and reading the selected source. The pinned 1.19.0 supports progress and cancellation for packing. It needs Node 22 or newer with npm.
- `gitnexus` builds and queries a source graph. The pinned 1.6.12 needs Node 22.18 or later in the 22.x line, or Node 24.11 or newer, with npm. Review the GitNexus PolyForm Noncommercial license for your use case. [Third-party notices](../THIRD_PARTY_NOTICES.md)
- `ast-grep` matches Go syntax by tree pattern. It needs Node 20 or newer with npm.

```powershell
python .agents/scripts/dependencies.py install --tools D:/Tools/xray-analysis --with repomix --with deadcode
python .agents/scripts/dependencies.py status --tools D:/Tools/xray-analysis --with repomix --with deadcode
```

`--all` selects every optional package. Install or update the local setup after adding optional MCP tools so the generated configuration can discover them. The analysis lock records the selected versions and the npm locks record package integrity. [Analysis lock](../.agents/dependencies/analysis-lock.json)

## Retry and diagnose

After a failed download or build, rerun the same command with the same tools directory. Go reuses a binary whose module identity and version already match. npm reconstructs the selected package's install from its lock. If existing npm metadata differs from the DevKit lock, review the discrepancy and choose a fresh tools directory for that version of DevKit. Keep binaries, dependencies and caches outside your source patches.
