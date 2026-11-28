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
