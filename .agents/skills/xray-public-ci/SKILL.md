---
name: xray-public-ci
description: Prepare, verify and follow an explicitly authorized filtered Xray public source export and exact-source CI. Require a user-supplied export manifest; never publish private working HEAD or history directly.
---

# Verify an authorized filtered Xray export

First identify whether the task is a public contribution from upstream
history, or testing approved source through a filtered public export.
Use the ordinary `xray-upstream-pr` workflow for the former. The export
workflow pins a completed private source SHA, public destination/ref,
allowlist, ancestry policy and required CI. The source owner supplies approved `.agents/project.json` and the committed `.agents/public-export.json`. The DevKit origin grants no source authority. Use only the chosen repository and publish when explicitly authorized. Package the DevKit itself with `devkit.py package`.

Run from the tooling directory using the reviewed policy:

```powershell
python -B .agents/scripts/public_export.py --repo D:/Work/Xray prepare --message "Describe the approved source revision"
$receipt = 'path returned by prepare'
python -B .agents/scripts/public_export.py --repo D:/Work/Xray verify $receipt
python -B .agents/scripts/public_export.py --repo D:/Work/Xray publish $receipt
```

Use the exact receipt from `prepare`. Require committed source/file/blob
correspondence and public-only/official ancestry. Exclude toolkit, process
and host paths and private history. Export only reviewed source. Do not use
an allowlist to sneak private instructions, credentials, logs or development
material into the public tree. Preserve unrelated refs and defaults.

Example: the public advertised SHA matches the receipt, one required Linux
check is PASS and the race gate is still running. Report the SHA and each
check's actual state. Keep the verification open until the required gates
finish or an exact blocker is known. A queued, missing, skipped or cancelled
check cannot satisfy an executed gate. Retry a demonstrated transient failure
on the same SHA and keep the original attempt. Correct a real failure in the
owning source and export a newly reviewed SHA.

Keep original fixtures, builds, relevant OS and race gates under `docs/WORKFLOW.md`.
Use exact conflicting accesses and blob/build ownership to attribute fixture
failures. A stock claim needs the matched clean adopted revision, toolchain,
flags and reproduced failure. Preserve actual FAIL counts. Fork-only contract
tests need a prior fork control or portable native probe if the clean upstream
lacks that API. Preserve fork obligations through the changed consumer.
Report source, artifact, device, network, performance and release evidence
as observed. CI export does not advance a consumer pin or create a PR, tag,
release, binary or visibility/default change.
