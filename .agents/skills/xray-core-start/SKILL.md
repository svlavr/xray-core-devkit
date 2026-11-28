---
name: xray-core-start
description: Initialize the explicitly selected Xray Core workspace and report exact branch, baseline, remotes, policy and dirty paths. Never starts an implementation or publication by itself.
---

# Verify the selected Xray source

Load the accepted task and source's applicable project instructions. From
configured standalone DevKit run:

```powershell
python -B .agents/scripts/session.py --source D:/Work/Xray-pr --source-info
python -B .agents/scripts/session.py --source D:/Work/Xray-pr --
```

Confirm root, branch, head and dirty overlay, then verify actual
`go_workspace` before relying on analysis. Source commands run in that tree;
DevKit scripts and skills remain in the toolkit directory. An installed
checkout can use its existing `check_core.py` after setup. An external worker
uses owner-generated `.local/workspace/worker.json` and verifies its root,
base, prepared queue and tool root instead.

For toolkit maintenance run `python -B devkit.py verify`,
`python -B audit.py` or `python -B .agents/scripts/workspace.py validate` in the
DevKit directory, depending on the check. If the source uses accounting,
record its adopted official pin and committed catalog/snapshot. Keep pending
changes and missing catalog explicit. Use a source-owner publication policy
only for the exact selected root/ref.

Example: the launcher identifies the intended PR and its local head, while
the tool reports another checkout. Treat the Go source as unresolved and
correct its root before analysis. A successful startup does not establish
a fresh remote tip. Use `remote_evidence.py` for the required live ref and
keep LIVE/REUSED/UNAVAILABLE evidence. Startup records the selected context
and does not perform later implementation, indexing or publication.
