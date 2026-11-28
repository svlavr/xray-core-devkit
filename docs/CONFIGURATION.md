# Configure the DevKit and bind a source session

Run setup in the DevKit directory containing `devkit.py`. The configured
DevKit can be a Git checkout or a verified ZIP. Select an Xray checkout at
session launch. Reuse the DevKit's host settings for every source branch on
that machine. [First setup](INSTALLATION.md)

## Setup and chat language

```powershell
python -B .agents/scripts/workspace.py setup --analysis-tools $tools --chat-language en
python -B .agents/scripts/workspace.py verify
python -B .agents/scripts/workspace.py language
python -B .agents/scripts/workspace.py language --set ru
```

Use `auto` to follow the user's language, `en` for English, `ru` for Russian,
or `zh-CN` for Simplified Chinese. First interactive setup can ask for the
language. An unattended first setup defaults to `auto`. Later setup runs keep
the saved choice if you omit `--chat-language`. The setting covers the
coordinator's direct user-facing replies. Agent assignments and internal
reports use English. Start a fresh session to adopt a changed preference.

Setup writes ignored host state to `.local/workspace/context.json` and
generated Codex settings to `.codex/config.toml` in the DevKit directory.
These track the tools path and supported host executables, role registration
and selected MCP settings. Keep account sign-in and credentials under your
usual Codex account settings. A setup conflict with an existing configuration
requires reviewing that file. Save local settings you want to reuse before
regenerating. An interrupted update of generated files can be retried using
the same setup command.

## Start a session for a branch or PR

```powershell
python -B .agents/scripts/session.py --source $target --source-info
python -B .agents/scripts/session.py --source $target --
```

Check both the reported DevKit and source directories, plus the source commit.
A session uses the DevKit for skill and role discovery. Give source shell
commands an explicit working directory and use source-absolute file paths for
patches. Before trusting Go references, check the returned `go_workspace`;
before trusting GitNexus, check graph provenance for the committed source.
For Repomix, check the selected sandbox and control the files included in
each bundle. Use a fresh session when selecting another source. [Go and MCP analysis](ANALYSIS.md)

The launcher resolves managed role paths to absolute DevKit paths. Source
choices alter the target in Go and GitNexus launchers and the Repomix sandbox.
The actual Codex project's trust, session permissions and account access
govern tool use. Use the selected source's own instructions when working on
its code. Repository-specific publication policy and comparison base belong
to the user-selected project. [Project scope](PROJECT_SCOPE.md)

## Roles and optional tools

```powershell
python -B .agents/scripts/session.py --list-roles
python -B .agents/scripts/session.py --source $target --role mu_investigator --exec --json "Confirm the source root and inspect the assigned caller."
```

The first command exposes the registered 21 roles. Each role has a description,
model and effort selection in its TOML. The catalog contains 24 skills.
A parent session keeps its own model. Ordinary roles use Sol 6.2 High, small
source lookups may use Luna High, and a named discriminator can go to Astra
6.2 High after collecting the relevant Sol evidence. Bounded Terra 6.1 High
presets apply to specific existing roles. Set up with the account and models
you actually use. A printed configuration or a local capability catalog is
distinct from a successful authenticated role launch. [Model routing](MODEL_ROUTING.md)

To use a different model for a role tier, rerun setup with the exact model ID.
For example, set `$workerModel` to an ID available to your Codex account.

```powershell
python -B .agents/scripts/workspace.py setup --analysis-tools $tools --worker-model $workerModel
python -B .agents/scripts/session.py --source $target --source-info
```

`--explore-model` configures the narrow explorer and `--deep-model`
configures the deep reviewer. Omit a flag to keep its saved value. Set a
flag to `default` to restore the bundled model for that tier. Check
`worker_models` in the source receipt and start a fresh session. Native and
direct role launches use the saved model selection. Bounded Terra presets
and the optional external runtime retain their separate model configuration.
Model overrides use the standard Codex context budget.

When using `--role`, put `--task <assignment.json>` before `--exec`. Give the
assignment a concrete objective, source identity, expected evidence and
authorized paths. Use read-only review by default. Nested workers are disabled
in the bundled roles. The coordinator chooses independent tasks up to the
available session capacity. The included native configuration has a ceiling
of 23 child sessions.

The baseline uses gopls. GitNexus and Repomix become available through the
installed optional tools. Android gopls is a separate opt-in analysis profile.
Regenerate setup and open a new session after changing the tool set. Inspect
the generated MCP entries with `--source-info` and verify the actual backend
by using its tool. [Dependency management](DEPENDENCIES.md) · [Analysis](ANALYSIS.md)

## Maintained settings

- `.codex/agents/*.toml` describes role competency and defaults.
- `.agents/orchestration/models.json` and `model-presets.json` define model routing
  and the bounded presets.
- `.agents/orchestration/context.json` supplies the context and compaction policy.
- `.agents/dependencies/analysis-lock.json` and adjacent dependency locks pin the
  distributed versions.
- `.agents/scripts/workspace.py` generates host settings, and `session.py` binds
  those settings to the selected source at launch.

Change maintained settings deliberately and validate a fresh session if you
customize the kit. See the file map for exact owners. [File map](FILES.md)

## Existing project integrations

Use the migration guide for first-generation installations inside an Xray
checkout. Existing source accounting and export workflows use a user-supplied
comparison base, ownership catalog and destination. A prepared external
implementation worker uses its own local queue and bound source. These are
separate workflows with their own setup and authority. [Migration](MIGRATION.md) ·
[Accounting and export](ACCOUNTING_AND_EXPORT.md) · [External orchestration](ORCHESTRATION.md)
