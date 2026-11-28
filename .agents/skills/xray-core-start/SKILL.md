---
name: xray-core-start
description: Initialize the explicitly selected Xray Core workspace and report exact branch, baseline, remotes, policy and dirty paths. Never starts an implementation or publication by itself.
---

# Selected source startup

Read the selected source's `AGENTS.md` and applicable overrides, the DevKit’s
`.agents/CODEX_PACK.md`, and the human’s accepted task. With standalone DevKit,
configure the host once in its directory and select the source at launch:

```powershell
python .agents/scripts/session.py --source D:/Work/Xray-pr --source-info
python .agents/scripts/session.py --source D:/Work/Xray-pr --
```

Verify source root, branch, revision, dirty state and the actual Go MCP
workspace before using analysis. Read scripts and skills from the DevKit root.
Run source commands and tests in the chosen Xray directory. A previously
installed checkout can run its existing `check_core.py` after workspace setup.

For toolkit maintenance, use the DevKit root containing `devkit.py`.
`python devkit.py verify`, `python audit.py` and
`python .agents/scripts/workspace.py validate` inspect the distribution and
catalog. Use `docs/PROJECT_SCOPE.md` and `docs/WORKFLOW.md` when the source
contract or accounting applies.

An external worker with owner-generated `.local/workspace/worker.json` instead
verifies its recorded root/base/local queue and actual Go MCP workspace. It
never inherits the integrator's checkpoint/publication authority. Skills and
roles live in the DevKit root. Setup generates local host configuration.
Source worktrees use that toolkit via their explicit source selection.

Report cwd, branch/HEAD, adopted official pin, actual remotes, expected-branch
policy, authorized publication boundary and dirty paths. Startup checks local
configuration; it does not prove a live remote branch tip. When needed use
`remote_evidence.py` and preserve LIVE/REUSED/UNAVAILABLE provenance. Do not
replace a failed network observation with a local or cached SHA labeled fresh.

`check_core.py` also reports committed source accounting under `docs/WORKFLOW.md`.
Use `.agents/metrics/modules.json` and `.agents/metrics/source-size.json` supplied
for this source scope. Missing/uninitialized metrics and pending candidate bytes
stay explicit. Verify HEAD with its committed catalog, not dirty worktree rules;
pending work is not a verified new footprint. No fetch/build/index is required
for source accounting. No private catalog or product contract is implied.

Map the current native owner and accepted gap before bounded implementation.
Use supplied current contracts/evidence, not a historical framework by association.
Record owners/state/locks/interfaces/dependencies and validation/stop rules before
editing. Startup never starts another task, refreshes an index, runs a platform
matrix, fetches, commits, pushes or exports source.
For uncertain capability work route to `xray-solution-research` and
`xray-feature-delivery`. Current contracts guide ownership and authorization;
their technical assumptions can be challenged on evidence. A routine authorized
repair does not require creating a new architecture package.
