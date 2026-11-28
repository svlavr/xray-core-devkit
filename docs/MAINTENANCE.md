# Maintain and qualify the public DevKit

The repository containing `devkit.py` is the scope for packaging and tooling
maintenance. Keep application code, repo-specific host settings, product
policy and local evidence outside the package. Use the owner-selected Xray
checkout when qualifying source behavior. [Project scope](PROJECT_SCOPE.md)

## Verify the distribution

From the DevKit directory, run the distribution tests and validate the catalog.

```powershell
python -B .agents/scripts/resource_guard.py --timeout 180 -- python -B -m unittest discover -s tests -v
python -B .agents/scripts/workspace.py validate
```

The catalog validation covers 23 maintained skills and 21 roles. Run focused
script tests for the changed behavior with one bounded executor. These examples
cover the source boundary, session construction and current workspace setup.

```powershell
python -B .agents/scripts/resource_guard.py --timeout 180 -- python -B -m unittest discover -s .agents/scripts -p test_source_worktree.py -v
python -B .agents/scripts/resource_guard.py --timeout 180 -- python -B -m unittest discover -s .agents/scripts -p test_session.py -v
python -B .agents/scripts/resource_guard.py --timeout 180 -- python -B -m unittest discover -s .agents/scripts -p test_workspace.py -v
```

Use an isolated source or host fixture when a test needs generated context.
The optional real gopls test accepts `XRAY_TEST_GOPLS` pointing to the supported
binary. Preserve test failures and explicit skips. A mock call provides
construction evidence, while a real backend call proves execution for the
reported source, environment and result.

## Review and package

Review the paths allowed by the manifest and check their actual content.
Verify portable scripts, examples, evidence links and third-party terms.
Keep credentials, project settings, private paths and binaries outside the
allowlist. Regenerate the public manifest only after reviewing the content.

```powershell
python -B devkit.py manifest
python -B devkit.py verify
python -B audit.py
python -B devkit.py package --output .local/dist/xray-core-devkit.zip
```

Choose a fresh output path. The archive contains the reviewed payload and
manifest. File hashes verify consistency with the manifest. Review the
contents and provenance of the publication separately.

Extract the archive into a clean directory, verify it and follow the
two-PR installation guide from the extracted copy. Compare actual
source paths and commits returned by the launcher, gopls and a review
assignment. Check that both source worktrees retain only source changes.
Exercise changed optional backends on the target they claim to support.
Review migration with a previously installed receipt, a locally edited
managed file, unrelated instructions and a retry after interrupted work.
Check the same setup and example commands in all three language guides.
[Installation](INSTALLATION.md) · [Migration](MIGRATION.md)

## Maintain compatible tools and roles

Update pins, lockfiles, support notes and qualification together. In particular,
gopls changes can affect location parsing, and GitNexus updates can change graph
identity and freshness. Preserve the captured tool versions and source IDs.

When changing role routing, verify launch settings, frozen packet inputs,
prepared-worker boundaries and one actual consumer of the changed route.
Preserve already admitted external jobs and their original configuration.
Do not transfer source-project model evaluation data into published presets.
Use the linked runtime and worker sections only when that optional mode is
in scope. [Model routing](MODEL_ROUTING.md) · [External orchestration](ORCHESTRATION.md)

## Upstream workflow review, 2026-11-28

The original role design used [VoltAgent profiles](https://github.com/VoltAgent/awesome-codex-subagents/tree/ad1150a764457c301609217ab0ef0efa1cac307a) for TOML role organization and [ECC](https://github.com/affaan-m/ECC/tree/e04ea0b9cc8248686edf5ac751cadff550e162b8) for scoped assignments and verification. The [VoltAgent comparison](https://github.com/VoltAgent/awesome-codex-subagents/compare/ad1150a764457c301609217ab0ef0efa1cac307a...9abe3279a0aa4ee518381af800ca1062398f5433) changed the model IDs for the Go, review and performance profiles. Keep the current local model routing and qualify workflow changes separately.

Several workflow concepts have independent upstream sources. The shipped role prompts and Xray examples are maintained here. Inspect the exact donor file and the consumers of any change before replacing a local workflow.

- Superpowers informed planning and deciding experiments. Its updated brainstorming guidance starts by inspecting the available context and focuses questions on choices that affect the implementation. Preserve those properties in a scoped Xray task. [Reviewed brainstorming revision](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/brainstorming/SKILL.md)
- BMAD's updated verification-gap guidance asks for a specific regression an assertion would miss. Use a changed caller, an input that distinguishes it and a neighboring valid case when assessing an Xray test. [Moved upstream verification guide](https://github.com/bmad-code-org/BMAD-METHOD/blob/e435a22574fe55722841086e5566420178b98df3/skills/method/bmad-build/review-prompts/verification-gap.md)
- Vercel's rule library illustrates how to package a local example and keep a large reference catalog searchable. Its React rules are useful as a documentation comparison. The installed Xray reviewers derive their criteria from Go consumers, tests and attributed Xray decisions. [Example rule](https://github.com/vercel-labs/agent-skills/blob/main/skills/react-best-practices/rules/async-defer-await.md)

When comparing review prompts, keep the model, source revision, task and tool access fixed. Include a defect and a valid near-neighbor. Record the decision, files actually read, web or MCP calls, elapsed time, and fresh and cached input separately. Measure the files copied to an external worker separately from the text consumed by a model. Preserve the previous prompt and its observations for comparison.

Fresh optional Linux workers now pin Gas City 1.5.1, Beads 1.3.4, Dolt 2.7.7 and Codex 0.172.0. The isolated install exercised all package hashes and installed versions, a local Beads issue lifecycle and a real worker Go workspace MCP call. Existing installations with Dolt 2.4.2 and Codex 0.166.0 can select their complete version set explicitly with `--runtime-set previous`. A separate disposable store round-trip and the Codex hook preflight supply partial upgrade evidence. Qualify existing production job resume and coordinate the binary and lock cutover before migrating live workers. The stock role pack's [skill-list change](https://github.com/gastownhall/gascity-packs/commit/796d7ecd73cf36792e5aa8ec771bcc33ee68cd00) affects seats with assigned skills. Verify the configured seats emit duplicate text before estimating savings. [Worker version sets](ORCHESTRATION.md#pinned-runtime-and-prerequisites)

Direct RPRX and Fangliding role sessions include their own local skill body once at launch. The reviewer can use the worked case even when the host restricts filesystem reads. Historical sources remain available for a particular attribution or changed premise. Detached advisory jobs select their assigned entrypoint by default; a coordinator can request additional exact files with `skill_resources` or complete packages with `skills`.

Four matched public review cases covered a faulty UDP route-reuse condition, a routing-only override that changed the dial destination, and their valid controls. Both instruction sets reached the correct verdicts in one pass per case. With the skill supplied to both models by the test harness, recorded whole-turn input was 133,749 tokens before and 132,888 after. This measures the four fixtures on one host; cache conditions differed. Test the actual launcher separately for file access and instruction delivery.
