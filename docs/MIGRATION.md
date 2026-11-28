# Move from a 1.x source installation

DevKit 2.0 runs from its own folder. Keep the existing Xray working copy with its
branches and local work. Set up the new DevKit separately using the
[installation guide](INSTALLATION.md).

The previous distribution remains available at
[the last 1.x commit](https://github.com/svlavr/xray-core-devkit/tree/62b0f676a565210999b8ecfc2de39aef3dacc71f)
and [its ZIP download](https://github.com/svlavr/xray-core-devkit/archive/62b0f676a565210999b8ecfc2de39aef3dacc71f.zip).
Use that distribution if you still need its `install` or `update` command.

## Preview the cleanup

Run this from the new DevKit root with the path to your existing Xray Git
checkout. Finish any old DevKit session that uses this checkout first.

```powershell
python devkit.py migrate --target D:/Work/Xray-core --dry-run
```

The preview uses the 1.x receipt at `.local/workspace/devkit-install.json`.
It lists unchanged managed files scheduled for removal, the managed guidance
block scheduled for removal, and paths that will be preserved. The path and
normalized content hash must match both the installed receipt and a version in
the [published 1.x inventory](../legacy-1x-manifest.json). Git-tracked files,
unknown files and changed content stay in place. Unrelated text in `AGENTS.md` stays byte-for-byte. Local edits to the managed
block are reported so you can reconcile the guidance yourself.

The existing `.gitignore` rules stay in place. They keep the old settings and
migration receipt out of pending Git changes. The migration reports existing
`.codex/config.toml`, `.codex/hooks.json` and local workspace context for your
review. Those files and account settings are left to the operator. Use the 2.0
launcher from the standalone DevKit directory to load the new profiles and MCP
settings.

If you have no 1.x receipt, start with the standalone installation guide.
For an old copy whose receipt is missing or points to another directory,
inspect its files manually. The migration requires a valid receipt for the
selected checkout.

## Apply the preview

```powershell
python devkit.py migrate --target D:/Work/Xray-core --apply
```

Apply the cleanup while the source checkout is idle. If an interruption
occurs, rerun the preview and apply again. The old receipt stays in place
until the cleanup completes, and missing files are skipped on retry. The
finished receipt records the result. The source repository, branches, remotes
and Codex account retain their existing configuration.
