# External orchestration

This optional Windows-to-WSL lane uses Gas City sessions, Beads work and Dolt
storage. Native Codex children remain available independently. Nothing connects
to a city until the user creates the ignored host context. The examples contain
synthetic paths. Role and pool names beginning with `mu-` are configurable naming
conventions, not a connection to another repository.

The standard DevKit workflow uses source-bound Codex sessions. This guide
covers the optional external runtime. A standalone batch requires an explicit
Xray source. Its input paths are relative to that checkout. Initialize the local context before previewing a batch.

```powershell
python -B .agents/scripts/orchestration.py init-context examples/orchestration.json
python -B .agents/scripts/orchestration.py batch $packet --source $target --plan $planDir
python -B .agents/scripts/orchestration.py batch $packet --source $target
python -B .agents/scripts/orchestration.py batch-status $batchId
```

The preview uses a new directory and records the selected files without submitting to a queue. Run the command without `--plan` only after configuring the worker runtime. If inputs change after preview, generate a new preview before submission.

External implementation via prepare/dispatch uses an already configured
Xray integration checkout and its local queue. Ordinary source work can use
the native or CLI role path from the DevKit. [Configuration](CONFIGURATION.md)

## Pinned runtime and prerequisites

[`.agents/runtime-lock.json`](../.agents/runtime-lock.json) pins Linux amd64 Gas City 1.5.1, Beads 1.3.4,
Dolt 2.7.7 and the complete Codex rust-v0.172.0 package by URL and SHA256.
The roles import in [`.agents/orchestration/city.toml`](../.agents/orchestration/city.toml) is also commit-pinned.
Do not use an unpinned curl-to-shell installer or replace an existing runtime.

The fresh Linux amd64 installation was exercised in a disposable prefix.
Beads 1.3.4 created, read and closed an issue through a new loopback Dolt 2.7.7
store. Codex 0.172.0 opened an isolated worker thread and returned the selected
Go workspace through the worker's gopls MCP adapter. The installed executables
reported every version in the lock. This test used a local worker checkout and
an empty Codex profile. Existing sessions, authenticated model turns and live
queue migration have separate rollout checks.

The launcher defaults to the current lock. For an existing worker environment
with Gas City 1.5.1, Beads 1.3.4, Dolt 2.4.2 and Codex 0.166.0, put
`--runtime-set previous` before the operation. The launcher checks all four
previous versions together. Any mixed installation stops before dispatch.

```powershell
python -B .agents/scripts/orchestration.py --runtime-set previous batch $packet --source $target
```

Existing saved launches keep their original inputs. Install the refreshed set
in a fresh distribution or deliberately plan the existing environment's cutover.
The installer refuses existing command links and prefixes. [Previous DevKit](https://github.com/svlavr/xray-core-devkit/tree/d09a75eb459448ad8e1e3e3d3250180c2a4a61b5)

The user must explicitly prepare a dedicated WSL2 Linux amd64 distribution,
unprivileged Linux user with its home at `/home/<user>`, outbound network access,
sufficient RAM/disk and Python 3.12+. The host adapter uses that home convention
for bootstrap files, the model catalog and Codex configuration. On an
Ubuntu/Debian distribution, install the operating-system
prerequisites inside that selected distribution:

```sh
sudo apt-get update
sudo apt-get install python3 ca-certificates git tmux jq procps lsof util-linux
```

Use Linux filesystem directories, with no Windows drive mounts available to the
worker. The user's selected distribution must contain this `/etc/wsl.conf`:

```ini
[automount]
enabled=false
[interop]
enabled=false
appendWindowsPath=false
```

After editing that distribution's file, terminate only that distribution from
Windows (`wsl --terminate Xray-Workers`) and reopen it. Do not reuse that example
name without selecting it yourself. `orchestration.py` checks the effective UID,
configuration and live mounts before dispatch. A VM-wide WSLInterop registration
can coexist with disabled per-distribution interop; this check does not claim a
separate kernel or a complete security sandbox.

Transfer a complete clean devkit copy into a new Linux staging directory
through `\\wsl.localhost\<distribution>\home\<user>\<staging>` from Windows.
Include hidden directories: the analysis installer needs `.agents/dependencies/`
and its npm lockfiles as well as `.agents/scripts/`, `.agents/orchestration/`
and the runtime lock. Exclude `.local/`, credentials and any unrelated source.
Do not enable drive mounts merely to access the source. With a staging copy at
`$HOME/devkit-bootstrap`, install exact locked runtime bytes:

```sh
cd "$HOME/devkit-bootstrap"
sudo python3 .agents/orchestration/install_runtime.py \
  --lock .agents/runtime-lock.json \
  --prefix /opt/xray-devkit-runtime --bin-dir /usr/local/bin
/usr/local/bin/gc version
/usr/local/bin/bd version
/usr/local/bin/dolt version
/usr/local/bin/codex --version
```

The installer downloads every locked archive, checks its SHA256, rejects archive
escapes and preserves the complete Codex package resource tree, including its
code-mode host, `rg` and `bwrap`. It refuses existing prefixes and existing command
links. It creates no distribution, account, city, queue, authentication or agent
session. A failed install may leave a partial newly created prefix after a local
filesystem error; inspect it and select a fresh destination before retrying.

Install the Go toolchain required by the target checkout (the current template
uses Go 1.27.0) and Node 24.18.0 **with npm**. Expose `go`, `gofmt`, `node` and
`npm` on the Linux user's noninteractive PATH, for example through the dedicated
distribution's `/usr/local/bin`. Windows invokes `wsl --exec` directly, so a PATH
export only in an interactive shell's startup file is insufficient. Check the
same launch environment from Windows, substituting the selected account:

```powershell
wsl -d Xray-Workers -u worker --exec sh -c 'command -v python3 git tmux go gofmt node npm; go version; node --version; npm --version'
```

Return to the staging copy in Linux. The worker analysis tools use the same
portable dependency installer as the host:

```sh
python3 .agents/scripts/dependencies.py install --tools "$HOME/xray-tools"
```

The tool pins include gopls v0.24.0. Run `python3 .agents/scripts/dependencies.py status --tools "$HOME/xray-tools"`
and the dependency verification documented in [INSTALLATION.md](INSTALLATION.md). A worker needs `$HOME/xray-tools/bin/gopls` and Go on its Linux
PATH; Windows gopls binaries cannot substitute for Linux worker tools. Configure
Git identity inside this dedicated user account before allowing worker commits.
Complete `/usr/local/bin/codex login` interactively using the user's own account.
Credentials stay in Linux `$HOME/.codex` and never enter examples, source bundles,
queues or commits. Run Codex once to obtain its current `models_cache.json`.
`configure` verifies that Luna, Terra 6.1, Sol 6.2 and Astra 6.2 support the maintained context
policy before admitting these settings. Unsupported access or changed context
capabilities block setup and need an explicit policy review.

## Worker public research tools

Generated worker context includes checkout-bound Go semantics plus public
Context7, grep.app and the qualified two-tool `exa_public_research` profile.
Exa uses `https://mcp.exa.ai/mcp?tools=web_search_exa,web_fetch_exa`, exposing only
`web_search_exa` and `web_fetch_exa` with 45-second startup/tool limits. Search
requires `query` and `objective`; fetch takes `urls`. Submit only public
questions, identifiers and URLs, never private source, contracts, credentials
or logs. No extra model agent, auth token or environment setting is installed.
The Exa table sets no approval override; inherited/default session approval
settings and actual parent permissions govern access.

The native Codex streamable HTTP search/fetch path has bounded operational
qualification. Distinguish that from generated-profile configuration, direct
HTTP-client behavior, workspace startup and future service availability;
retain failed attempts rather than erasing them after a different path passes.
There is no fixed anonymous-rate guarantee. Primary MCP settings remain
unchanged. Verify needed operations in the actual generated worker environment
and record its root/profile/execution identity without exporting private inputs.
Updating the maintained worker generator requires explicit external configure
deployment and fresh worker sessions, not a global restart or silent profile copy.
See [MCP configuration](CONFIGURATION.md#roles-and-optional-tools) and
[service notices](../THIRD_PARTY_NOTICES.md#public-worker-web-retrieval).

## Select a new host connection

Copy [examples/orchestration.json](../examples/orchestration.json) to an ignored local editing location, choose
its distribution, user, city, local bare queue, rig, worker worktree base and
analysis-tools paths, and optionally set a credential-free HTTP(S) proxy endpoint.
All stores except a rig beneath its city must be disjoint. Keep the rig name
`mu-core` with this maintained policy. The orchestration adapter and model target
map deliberately use that name consistently; changing it requires updating those
settings together. From the Windows integration checkout:

```powershell
python .agents/scripts/orchestration.py init-context .local/edited-orchestration.json
```

This generates `.local/workspace/orchestration.json` with the current checkout
root. It refuses to overwrite an existing connection. Host values, proxy settings,
model caches and receipts remain ignored. `init-context` performs no WSL call.
This adapter is a Windows host entrypoint; its external runtime runs in WSL.

## Initialize the independent queue, city and rig

Complete [project scope](PROJECT_SCOPE.md) and [host setup](INSTALLATION.md)
first so `workspace.py` accepts the intended repository,
current branch and baseline. Commit the source/tool state selected for workers;
read-only batches can separately capture bounded dirty source bytes. Do not reuse
another project's queue or city. Implementation workers require the explicitly
selected Xray source repository with `module github.com/xtls/xray-core` and the
integrated toolkit; the devkit repository alone is not such a source checkout.
Create the following initial bundle from the
Windows integration checkout, using the configured **local expected branch**:

```powershell
$sourceBranch = 'codex/integration' # replace with workspace policy expected_branch
git -c gc.auto=0 -c maintenance.auto=false bundle create .local/workspace/seed.bundle $sourceBranch
```

Use the selected WSL UNC share to copy that bundle to the Linux user's staging
directory. In the new Linux account, adapt these paths to the ignored host
context. These commands create new objects; an existing destination requires
inspection instead of reinitialization:

```sh
sudo install -d -m 755 -o "$(id -un)" -g "$(id -gn)" \
  /srv/xray-city /srv/xray-worktrees /srv/xray-queues
# Choose queue_origin /srv/xray-queues/source.git in your host context.
source_branch=codex/integration  # same expected_branch as the exported bundle
/usr/bin/git -c gc.auto=0 -c maintenance.auto=false init --bare /srv/xray-queues/source.git
/usr/bin/git --git-dir=/srv/xray-queues/source.git fetch \
  "$HOME/devkit-bootstrap/seed.bundle" "$source_branch:refs/heads/$source_branch"
/usr/bin/git --git-dir=/srv/xray-queues/source.git symbolic-ref HEAD "refs/heads/$source_branch"
/usr/bin/git clone /srv/xray-queues/source.git /srv/xray-city/mu-core
/usr/local/bin/gc init /srv/xray-city --template minimal --providers codex --default-provider codex --no-start
```

`--no-start` is required here: GC 1.5 otherwise registers and starts the city
during initialization, before the maintained model policy and worker inputs are
installed. Initialization still writes the city and ledger and may fetch its
native pack imports; it is not a read-only probe.

The rig's only remote
must be the absolute local queue path, for both fetch and push. No GitHub remote,
credential helper, private integration URL or personal source state is sent to
workers by the setup adapter. The source bundle itself contains the selected
branch's reachable history; review that history before transferring it.

Then run `configure` from Windows. It preserves registered rigs and unrelated
settings, installs hash-addressed immutable helper bundles beneath
`/usr/local/lib/mu-runtime/bundles/`, adds
the pinned rig roles import and city-scoped adviser directories, validates the
explicit model policy, and trusts only the four exact reviewed native hooks.
It creates missing hooks from the reviewed GC 1.5 template; a changed or extra
existing hook blocks setup. Native fingerprints are derived from the reviewed
commands with the selected city path and checked against Codex's native inventory.
This action writes the selected Linux user's Codex configuration: it trusts the
exact city/rig roots and the verified hook identities through Codex's native
configuration API. It initializes a missing `config.toml` and preserves unrelated
existing settings. Helper installation uses a bounded root invocation in that
selected distribution. It does not start an agent or submit a model request.

```powershell
python .agents/scripts/orchestration.py configure
```

Register the new rig from Linux only after that configure operation has installed
the default pinned roles import:

```sh
/usr/local/bin/gc --city /srv/xray-city rig add /srv/xray-city/mu-core --name mu-core --prefix xr
/usr/local/bin/gc --city /srv/xray-city config show
```

Verify the new rig's resolved pack pin, local queue remotes, models, helpers and
paths before the first run. If initialization installed any unexpected LLM role,
suspend it explicitly before starting. Only then, from Windows:

```powershell
python .agents/scripts/orchestration.py configure
python .agents/scripts/orchestration.py prepare
python .agents/scripts/orchestration.py start
python .agents/scripts/orchestration.py status
```

`prepare` rejects active/pending rig work and transfers only the exact committed
HEAD. It records excluded nonignored dirty paths/status in the ignored wave
receipt and result; those bytes are neither copied as source nor changed or
required to be committed. This source identity is separate from current tooling
frozen for a task. Advisory snapshots can still capture exact bounded dirty bytes. It
exports the exact integration HEAD through a Git bundle into the local queue,
checks the transferred commit, records a persistent wave/bead ID, and provisions
all 23 source-pinned native GC worktrees before admitting the worker pool config.
It reloads a running controller; for a positively observed stopped controller it
reports `reload: deferred_stopped`, and the later `start` reads the prepared
configuration. Unknown/starting controller state and a live reload failure remain
errors; preparation never starts a controller to hide them.
Its manifest includes the city, source SHA, generation, queue, worktree base and
analysis-tools root. Each pre-start revalidates the slot and local queue, generates
worker-only ignored context. Before execution a new city-bound implementation launch verifies its frozen
neutral tooling root has no Git ancestry, validates the prepared source checkout
separately and checks the effective native inventory is exactly its four trusted
hooks. Trust remains invocation-only; user configuration is not changed.
Workers read [PROJECT_SCOPE.md](PROJECT_SCOPE.md) and their dispatched write set. They may
create local handoff commits only when that exact assignment explicitly
authorizes them, within their isolated root/base/local queue. They never publish.
Integration, review and publication belong to the main coordinator.

## Dispatch, inspect and resume

Model routing is explicit: bounded lookup uses Luna High; the five matching
`task.preset` scopes use Terra 6.1 High; broader ordinary implementation and
analysis/review use Sol 6.2 High. Read [initial model selection](MODEL_ROUTING.md).
Luna/Terra unresolved work returns context without an automatic model retry ladder.
A named technical discriminator still
unresolved after a Sol attempt, with its evidence attached, may enter the single
Astra 6.2 High city-scoped pool. Missing files, access and unrun validation request
context instead of escalating. An unchanged Astra question is not repeated.
Worker pools are bounded to 23. The city-wide session ceiling is 25, including the
coordinator and deterministic dispatcher; capacity is a ceiling, not a launch quota.

A one-task packet contains `kind`, a one-line `title`, scoped `body` and, for a
selected competency, `role` from the maintained catalog. Optional `skills` names
add actual installed skill packages, including `adversarial-reviewer`,
`security-threat-model` and `handoff`. Main selects the role from its description;
putting a role name in the body alone does not apply its profile. Generic packets
retain kind-based routing without claiming a specialist. Named Astra packets
must explicitly select `mu_deep_reviewer` and include the Sol evidence gate.
An alternate initial selection adds `preset`, `bounded: true` and no cross-owner
scope; the preset must match the exact selected role and kind. Its full scope,
acceptance and model/policy identities are frozen with the existing role/skills.
Already saved exact packets recover their original bindings before new admission
policy is applied; updates do not rewrite active jobs or closed results.

Implementation targets `mu-core/codex` and requires `base`, exact relative
`write_set` paths, `acceptance`, `validation` and `stop_conditions`, plus a
prepared source wave matching that base. Its bead lives in the `rig:mu-core`
namespace with a `mux-` ID. Advisory beads live in the city namespace with `mc-`
IDs. Sessions themselves remain city-scoped. Every show/create/comment/claim
operation must use the assigned bead's store; use `gc bd --rig mu-core` for
implementation task operations. An old cross-store implementation receipt stops
for reconciliation without mutating or deleting the existing job.

Both routes freeze launch inputs before admission and reuse durable native IDs
on replay. `sources` uses the batch alias/ref/path schema below; the host copies
and verifies those exact bytes. Advisory packets without source aliases can
perform scoped public research, but must not claim missing local source evidence.
Do not pass Windows paths:

```powershell
python .agents/scripts/orchestration.py dispatch .local/task.json
```

For independent read-only lanes, use a verified batch. A minimal packet for the
selected source repository containing `go.mod` is:

```json
{
  "batch_id": "example-analysis",
  "sources": {"current": {"ref": "WORKTREE", "paths": ["go.mod"]}},
  "jobs": [
    {"key": "module", "kind": "explore", "bounded": true,
     "title": "Identify module declaration", "body": "Read supplied go.mod and report the module path.", "inputs": ["current"]},
    {"key": "toolchain", "kind": "review",
     "title": "Inspect toolchain requirements", "body": "Read supplied go.mod and report explicit toolchain constraints.", "inputs": ["current"]}
  ]
}
```

```powershell
python .agents/scripts/orchestration.py batch .local/batch.json --source $target
python .agents/scripts/orchestration.py batch-status example-analysis
python .agents/scripts/orchestration.py gc -- session list --json
python .agents/scripts/orchestration.py gc -- bd show TASK-ID --json
python .agents/scripts/orchestration.py stop
```

Batches select explicit aliases and regular file paths from WORKTREE, HEAD or a
full commit SHA. Inputs are limited to 512 files, 8 MiB each and 64 MiB total.
Path guards reject Git storage, generated host context and reserved credential
filenames such as `.env`, `auth.json` and `credentials.json`. They do not scan
file contents or recognize every secret filename; review every selected input,
including files such as `.env.production` or key files, before dispatch. Bytes and a
manifest are verified on Windows and in the Linux reader namespace. Worktree
read races, aliases, links, corrupt copies and namespace changes block dispatch.
A batch can carry 1–23 tasks. Tasks are created before routing; all ready tasks are
routed before monitoring. Persistent IDs and task hashes allow resuming the same
packet after an uncertain create/sling outcome without duplicating jobs.
Never regenerate an ID to hide an unknown mutation outcome.

Workers save result comments using `status: DONE`, `status: NEEDS_CONTEXT` or
`status: UNRESOLVED_TECHNICAL`, including locations, facts, inference and missing
inputs, then follow native drain. A closed task alone does not prove success:
`batch-status` requires a saved DONE result. Native status can be cached or partial;
inspect exact task/session IDs and comments. A timeout is an unknown outcome;
reconcile before retrying. The general `gc -- ...` passthrough retains native
sessions, rigs, queues, Beads and Dolt functionality and is not a replacement
scheduler. Native commands remain real mutations and require their normal task
authority. `stop` releases this adapter's owned keepalive only after native stop
succeeds; it does not delete stores, worktrees or history.

## Frozen execution identity

Before native creation the receipt binds profile SHA256, exact instructions,
model/effort, selected skill packages and their references, public authority docs,
and the needed helper/configuration bytes. Source HEAD identifies committed
source; per-file hashes separately identify captured WORKTREE documents and
selected current tooling. A dirty document is never described as the HEAD blob.
Aliases and the `tooling` namespace cannot collide. Combined inputs retain the
512-file/64-MiB cap. No private project plans or host settings are copied as source
inputs; the adapter creates only minimal ignored context for the frozen reader.

Before bootstrap, native Gas City creates and overlays each adviser's mutable
`.gc/mu-advisers/{{.AgentBase}}` work directory as its Linux user. Concrete pool
slots expand to distinct paths. GC owns those mutable overlays and may restage
CITY/RIG hook files too; they are never authority for new frozen hooks. The host
generator writes the template only; it does not create those directories via
Windows UNC. Bootstrap then changes to its bound task root.

Each adviser starts in its own frozen tooling directory and reads only its
assigned source aliases. It has public retrieval configuration without a Go MCP.
Mutable launch receipts and scratch live in a separately prepared run directory
created by the selected Linux user, outside immutable inputs. New city-bound
implementers also run Codex from the frozen tooling root outside Git, avoiding
Codex 0.166 linked-worktree hook redirection to a mutable common rig. Their
separately validated `source_root`, Go MCP, launch receipts and scratch remain
in the prepared worker. Every source command must specify that exact source
workdir and use absolute source paths; read its AGENTS instructions first.
Implementation bundles retain all 23 maintained skills; advisory bundles
retain selected packages. The role, source MCP and four trusted hook identities
reach the invocation as TOML-safe overrides. Parent permission modes, approvals
and explicit selectors stay inherited. Native-normalized legacy workspace-write
roots are preserved in order, deduplicated and extended with only source_root.
That invocation-only field does not synthesize grants for modern/custom profiles.
Relative CLI root values follow the actual neutral Codex cwd. No automatic
`--add-dir` is introduced, so read-only callers avoid its native startup error.

The provider's start/resume commands use a content-addressed deployed bundle.
The trigger metadata selects a hash-bound job bootstrap, which re-executes those
pinned bytes before loading job-specific helpers. Profile/helper changes apply
to new snapshots; active jobs and resumes keep their original frozen inputs.
`configure` retains old deployed bundles and receipts. Before the first provider
switch it records existing unbound native task/session identities in ignored
`legacy-jobs.json`. Native session wisps come from `session list --state all`,
separately from city/rig task lists. The record is copied into the immutable deployment and bound by exact path/hash
in start and resume commands. A retry after failure before that provider switch
recaptures legitimate work still using the original provider. Once the installed
provider contains the exact binding, configure verifies/preserves it and never
adds newer unbound identities.

GC can replace a session's recorded provider command before wake. When trigger
environment fields are absent, the loader therefore reads the real city session's
`gc.trigger_bead_id` and `gc.trigger_bead_store_ref`. Bound tasks still use their
original frozen helpers. Retained pre-upgrade unbound identities use the original
generic Codex argv/cwd automatically, with explicit legacy attribution and no
invented role/profile evidence. New unbound tasks and partial immutable bindings
cannot use that compatibility path. Closed work stays closed; no automatic
relaunch, reopen, deletion or task rewrite occurs. Preserve active sessions and
uncollected results, including the one-time identity record.

New snapshots construct their hook bytes from the reviewed explicit-city
template, never by copying mutable CITY/RIG hooks. Configure/start/dispatch/batch
do not automatically trust or reconcile global city hooks. The strict native
admin helper remains available separately. Per-job project/hook trust is
invocation-only. Changed or extra hooks fail qualification; the bootstrap never
replaces hooks or installs a blanket trust bypass. New launch manifests bind the explicit
validated city; bootstrap rejects a different native `GC_CITY`. GC 1.5.1's city
is rendered with literal single quotes and SessionStart's matcher is `startup`.
Expected Codex hook fingerprints come from that reviewed document, never from
untrusted native `currentHash` values. Source bytes are checked around native
inventory/trust operations; duplicate JSON keys, aliases and unknown/mixed groups
fail closed. New roots are prepared without replacing old immutable bundles.
Existing frozen jobs retain their own helper and hook bytes; current code does
not migrate an old unquoted template automatically.

## Validation boundary and recovery

Synthetic unit tests run without WSL or model credentials. They verify config
preservation, explicit routing/single deep pool, batch byte fidelity and replay,
worker alias rejection and reviewed hook fingerprints. An optional installed
gopls test runs only when gopls is on PATH or `XRAY_TEST_GOPLS` is set.

```powershell
python .agents/scripts/resource_guard.py --timeout 180 -- python -m unittest discover -s .agents/scripts -p test_role_profiles.py
python .agents/scripts/resource_guard.py --timeout 180 -- python -m unittest discover -s .agents/scripts -p test_session.py
python .agents/scripts/resource_guard.py --timeout 180 -- python -m unittest discover -s .agents/scripts -p test_role_bootstrap.py
python .agents/scripts/resource_guard.py --timeout 180 -- python -m unittest discover -s .agents/scripts -p test_orchestration.py
python .agents/scripts/resource_guard.py --timeout 180 -- python -m unittest discover -s .agents/scripts -p test_agent_batch.py
python .agents/scripts/resource_guard.py --timeout 180 -- python -m unittest discover -s .agents/scripts -p test_model_router.py
python .agents/scripts/resource_guard.py --timeout 180 -- python -m unittest discover -s .agents/scripts -p test_worker_context.py
python .agents/scripts/resource_guard.py --timeout 180 -- python -m unittest discover -s .agents/scripts -p test_runtime_hooks.py
```

No external Luna/Sol/Astra execution, WSL provisioning, real queued model run or
end-to-end product/runtime acceptance is established by these tests. First-run
qualification must separately record exact runtime versions, hashes, source SHA,
context/catalog admission, task/session IDs, verified model/effort, result comments,
resource use and clean stop. Retain `.local/workspace` wave/batch receipts when
recovering interrupted work. Inspect `preparing-wave.json` and the native issue
before resuming a preparation. Preserve live or unrelated queues and worktrees;
this kit provides no automatic destructive cleanup or publication step.

The release lock can be checked against upstream release metadata and the hook
protocol can be checked against the pinned source without starting WSL. Those
checks establish artifact identity and API compatibility only. A model catalog
is not an account entitlement test; each selected model needs an explicitly
authorized successful request before its execution can be called qualified.
Do not create a city, log in, or run a model merely to replace an UNKNOWN gate
with a passing label.

Pinned implementation references: [GC init](https://github.com/gastownhall/gascity/blob/v1.5.1/cmd/gc/cmd_init.go),
[GC rig commands](https://github.com/gastownhall/gascity/blob/v1.5.1/cmd/gc/cmd_rig.go),
[GC worktrees](https://github.com/gastownhall/gascity/blob/v1.5.1/cmd/gc/cmd_worktree.go),
[Beads task creation](https://github.com/gastownhall/beads/blob/v1.3.4/cmd/bd/create.go),
[GC hook rendering](https://github.com/gastownhall/gascity/blob/v1.5.1/internal/hooks/hooks.go),
[Codex hook discovery](https://github.com/openai/codex/blob/rust-v0.166.0/codex-rs/hooks/src/engine/discovery.rs)
and [native identity hashing](https://github.com/openai/codex/blob/rust-v0.166.0/codex-rs/config/src/fingerprint.rs).
The versioned [Codex hook schema](https://github.com/openai/codex/blob/rust-v0.166.0/codex-rs/app-server-protocol/schema/typescript/v2/HookMetadata.ts)
and [configuration edits](https://github.com/openai/codex/blob/rust-v0.166.0/codex-rs/app-server-protocol/schema/typescript/v2/ConfigBatchWriteParams.ts)
own the native trust API. See also the official [app-server handshake](https://learn.chatgpt.com/docs/app-server#initialization).
