---
name: xray-fork-checkpoint
description: Checkpoint a completed verified and independently reviewed owned Xray slice within the human's explicit repository policy. Commit or non-force push only when authorized for the exact root and ref; never publish private working history through a source export.
---

# Checkpoint the reviewed owned slice

An explicit task or saved source-owner policy supplies commit/push authority
for the exact root and ref. Run the approved checkpoint upon successful
completion. Report reviewed local state if publication was not selected. Main
owns integration and validates the combined bytes. Review the exact staged
slice independently. A worker commit is a local handoff. Check root,
branch, base, expected remote/ref and staged/dirty overlap before staging an
owned allowlist. Keep unrelated changes and exclude secrets, host state,
captures, archives and binaries.

If the source uses accounting, start with the reviewed
`.agents/metrics/modules.json` and real adopted upstream SHA. Run from the
DevKit folder with the selected source path:

```powershell
$sourceRepo = 'D:/Work/Xray'
$officialBase = '<adopted-official-SHA>'
python -B .agents/scripts/ownership_map.py --repo $sourceRepo --source INDEX
python -B .agents/scripts/source_size.py snapshot --repo $sourceRepo --source INDEX --upstream $officialBase --output "$sourceRepo/.agents/metrics/source-size.json"
# Review and stage the generated snapshot with the owned slice before verifying INDEX.
python -B .agents/scripts/source_size.py verify --repo $sourceRepo --source INDEX
```

Stage the snapshot before INDEX verification. Repeat verification against
HEAD after committing. Report exact files/per-file lengths, shared accounting
counted once and added/deleted/net by category with baseline/catalog changes.
Keep missing required inputs explicit. Keep Git sequential, bounded and
maintenance-disabled. Ordinary upstream contributions use their authorized
public source workflow.

Example: an authorized push exits successfully, but the exact remote ref
cannot be observed. Retain the local SHA and record LOCAL_ONLY until
verification succeeds. Use `remote_evidence.py` with exact remote, ref,
expected SHA and fresh ignored receipt. Report PUBLISHED, LOCAL_ONLY or
NO_CHECKPOINT with the reason. If a ref or candidate changed, reassess its
exact identity before retrying. A checkpoint can complete an owned slice
while the enclosing task still has required work.

A filtered source export follows separately selected authority and its own
manifest. Never publish private working history. Keep PR, release, tag,
artifact, default/visibility and retirement operations within explicit authority.
