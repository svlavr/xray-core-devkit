"""Validate installed Xray tools and generate checkout-local ignored host settings."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[2]
CONTEXT = ROOT / '.local/workspace/context.json'
FLAGS = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
HOST_FILES = ('.local/workspace/context.json', '.codex/config.toml')
TEMP_PROBE = '.local/workspace/.setup-probe.tmp'
PROJECT_KEYS = {'baseline', 'expected_branch', 'integrating_url', 'integrating_branch',
                'public_url', 'public_branch', 'anchor', 'public_push_mode'}
MANAGED_ROLES = {'mu_explorer', 'mu_investigator', 'mu_upstream_researcher', 'mu_go_worker',
                 'mu_reviewer', 'mu_critical_reviewer', 'mu_performance_reviewer', 'mu_deep_reviewer',
                 'mu_solution_researcher', 'mu_behavior_reviewer', 'mu_simplicity_reviewer',
                 'mu_innovator', 'mu_design_critic', 'mu_test_architect', 'mu_agent_evaluator',
                 'mu_protocol_reviewer', 'mu_concurrency_reviewer', 'mu_security_reviewer',
                 'mu_build_qualifier', 'mu_rprx_reviewer', 'mu_fangliding_reviewer'}
MANAGED_SKILLS = {'adversarial-reviewer', 'handoff', 'security-threat-model', 'xray-code-analysis',
                  'xray-core-start', 'xray-fork-android-validation', 'xray-fork-checkpoint',
                  'xray-fork-implement', 'xray-fork-research', 'xray-orchestration', 'xray-public-ci',
                  'xray-solution-research', 'xray-feature-delivery', 'xray-design-exploration',
                  'xray-decision-experiment', 'xray-agent-evaluation',
                  'xray-protocol-compatibility', 'xray-runtime-qualification', 'xray-upstream-direction',
                  'xray-upstream-authoring', 'xray-upstream-pr', 'xray-rprx-review',
                  'xray-fangliding-review', 'xray-meow-review'}


def standalone(root=None):
    root = ROOT if root is None else root
    return (root / 'devkit.py').is_file() and not (root / 'go.mod').exists()


def context_path():
    return ROOT / '.local/workspace/context.json'


def project_settings(*, root=None):
    root = ROOT if root is None else root
    path = host_target('.agents/project.json', root=root)
    if not path.exists():
        return {}
    value = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(value, dict):
        raise RuntimeError('Project settings must be a JSON object')
    unknown = set(value) - PROJECT_KEYS
    if unknown:
        raise RuntimeError('Unknown project settings: ' + ', '.join(sorted(unknown)))
    if any(not isinstance(item, str) or not item for item in value.values()):
        raise RuntimeError('Project settings must contain nonempty string values')
    return value


def policy():
    """Return local selections plus optional user-owned project overrides."""
    path = context_path()
    value = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
    if not isinstance(value, dict):
        raise RuntimeError('Host context must be a JSON object')
    project = project_settings()
    for key in ('baseline', 'expected_branch'):
        if key in value:
            project.pop(key, None)
    value.update(project)
    return value


def git_executable():
    direct = Path('C:/Program Files/Git/mingw64/bin/git.exe')
    found = str(direct) if direct.is_file() else shutil.which('git')
    if not found:
        raise RuntimeError('Git executable unavailable')
    return found


def git(*args):
    result = subprocess.run([git_executable(), '--no-optional-locks', '--no-pager', '-c', 'core.fsmonitor=false',
                             '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(ROOT), *args],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, encoding='utf-8',
                            creationflags=FLAGS, timeout=20)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or 'Git check failed: ' + ' '.join(args))
    return result.stdout.strip()


def repository_guard(selection=None):
    p = dict(policy() if selection is None else selection)
    if Path(git('rev-parse', '--show-toplevel')).resolve() != ROOT.resolve():
        raise RuntimeError('Unexpected repository root')
    branch = git('branch', '--show-current')
    if not branch:
        raise RuntimeError('A named working branch is required; detached HEAD is unsupported')
    if p.get('expected_branch', branch) != branch:
        raise RuntimeError('Unexpected working branch; rerun setup after selecting the intended branch')
    baseline = p.get('baseline') or git('rev-parse', 'HEAD')
    if not re.fullmatch(r'[0-9a-fA-F]{40}', baseline):
        raise RuntimeError('Baseline must be a full 40-character commit SHA')
    resolved = git('rev-parse', '--verify', '--end-of-options', baseline + '^{commit}')
    if resolved.lower() != baseline.lower():
        raise RuntimeError('Baseline must identify the exact selected commit')
    git('merge-base', '--is-ancestor', resolved, 'HEAD')
    module = (ROOT / 'go.mod').read_text(encoding='utf-8')
    if not re.search(r'^module\s+github\.com/xtls/xray-core\s*$', module, re.M):
        raise RuntimeError('Wrong Go module; expected github.com/xtls/xray-core')
    p.update(expected_branch=branch, baseline=resolved, baseline_kind='user-selected-comparison')
    return p


def validate():
    from role_profiles import preset_policy
    from language_policy import WORKER_INSTRUCTIONS
    roles = sorted((ROOT / '.codex/agents').glob('*.toml'))
    skills = sorted((ROOT / '.agents/skills').glob('*/SKILL.md'))
    missing_roles = MANAGED_ROLES - {path.stem for path in roles}
    missing_skills = MANAGED_SKILLS - {path.parent.name for path in skills}
    if missing_roles or missing_skills:
        raise RuntimeError('Missing toolkit components: roles=' + ','.join(sorted(missing_roles))
                           + '; skills=' + ','.join(sorted(missing_skills)))
    for path in (path for path in roles if path.stem in MANAGED_ROLES):
        d = tomllib.loads(path.read_text(encoding='utf-8'))
        name = path.stem
        model = 'gpt-6-luna' if name == 'mu_explorer' else 'gpt-6.2-astra' if name == 'mu_deep_reviewer' else 'gpt-6.2-sol'
        sandbox = 'workspace-write' if name == 'mu_go_worker' else 'read-only'
        if (d['name'], d['model'], d['model_reasoning_effort'], d['sandbox_mode']) != (name, model, 'high', sandbox):
            raise RuntimeError('Role policy mismatch: ' + name)
        if not d.get('developer_instructions', '').lstrip().startswith(WORKER_INSTRUCTIONS):
            raise RuntimeError('Internal worker language policy mismatch: ' + name)
        if d.get('agents', {}).get('enabled') is not False:
            raise RuntimeError('Nested native agents must remain disabled: ' + name)
    for path in (path for path in skills if path.parent.name in MANAGED_SKILLS):
        parts = path.read_text(encoding='utf-8').split('---', 2)
        if len(parts) != 3:
            raise RuntimeError('Missing skill frontmatter: ' + str(path))
        header = parts[1]
        if not re.search(r'^name: ' + re.escape(path.parent.name) + r'\s*$', header, re.M) or not re.search(r'^description: .+', header, re.M):
            raise RuntimeError('Skill metadata mismatch: ' + str(path))
    if not (ROOT / '.agents/CODEX_PACK.md').is_file():
        raise RuntimeError('Missing toolkit instructions: .agents/CODEX_PACK.md')
    preset_policy(ROOT)
    return {'skills': len(MANAGED_SKILLS), 'roles': len(MANAGED_ROLES),
            'additional_skills': sorted(path.parent.name for path in skills if path.parent.name not in MANAGED_SKILLS),
            'additional_roles': sorted(path.stem for path in roles if path.stem not in MANAGED_ROLES)}


def configuration(python, analysis_tools=None, node=None, *, source=None, chat_language='auto',
                  model_overrides=None):
    from context_policy import toml_settings
    from language_policy import primary_instructions
    from role_profiles import DEFAULT_WORKER_MODELS, checked_model_overrides
    models = checked_model_overrides({} if model_overrides is None else model_overrides)
    overrides = generated_role_profiles(models)
    quote = lambda value: json.dumps(str(value), ensure_ascii=False)
    text = '' if models else toml_settings()
    text += ('developer_instructions = ' + quote(primary_instructions(chat_language)) +
             '\n\n[features]\nmulti_agent_v2 = true\ndefer_mailbox_preemption = true\n'
             '\n[agents]\nenabled = true\ndefault_subagent_model = ' +
             quote(models.get('ordinary', DEFAULT_WORKER_MODELS['ordinary'])) +
             '\ndefault_subagent_reasoning_effort = "high"\n'
             'max_concurrent_threads_per_session = 23\ninterrupt_message = true\n')
    for role in sorted((ROOT / '.codex/agents').glob('*.toml')):
        if role.stem not in MANAGED_ROLES:
            continue  # Source-owned roles remain available through native discovery.
        d = tomllib.loads(role.read_text(encoding='utf-8'))
        config_file = str(ROOT / overrides[role.stem][0]) if role.stem in overrides else 'agents/' + role.name
        text += (f'\n[agents.{d["name"]}]\ndescription = {quote(d["description"])}\n'
                 f'config_file = {quote(config_file)}\n')
    if source is not None or not standalone():
        go_tools = ['go_workspace', 'go_search', 'go_file_context', 'go_package_api',
                    'go_symbol_references', 'go_diagnostics']
        profiles = [('xray_gopls_windows', 'gopls', 'windows', go_tools),
                    ('xray_gopls_android', 'gopls', 'android', go_tools),
                    ('xray_gitnexus', 'gitnexus', None,
                     ['list_repos', 'query', 'context', 'impact', 'trace', 'check',
                      'graph_prepare', 'graph_status', 'graph_wait', 'graph_cancel'])]
        graph_enabled = bool(node and analysis_tools and (Path(analysis_tools) /
            'gitnexus/node_modules/gitnexus/dist/cli/index.js').is_file())
        for name, backend, profile, allowed in profiles:
            args = [str(ROOT / '.agents/scripts/xray_mcp.py'), backend]
            if profile:
                args += ['--profile', profile]
            if source is not None:
                args += ['--root', str(source)]
            enabled = 'true' if profile == 'windows' or (backend == 'gitnexus' and graph_enabled) else 'false'
            text += (f'\n[mcp_servers.{name}]\nenabled = {enabled}\n'
                     'default_tools_approval_mode = "auto"\n'
                     f'command = {quote(python)}\nargs = {json.dumps(args, ensure_ascii=False)}\n'
                     f'enabled_tools = {json.dumps(allowed)}\nstartup_timeout_sec = 60\ntool_timeout_sec = 240\n')
        if analysis_tools and node:
            repomix = Path(analysis_tools) / 'repomix/node_modules/repomix/bin/repomix.cjs'
            if repomix.is_file():
                args = [str(ROOT / '.agents/scripts/resource_guard.py'), '--relay', '--',
                        str(node), str(repomix), '--mcp', '--sandbox', str(source or ROOT)]
                text += ('\n[mcp_servers.xray_repomix]\nenabled = true\n'
                         f'command = {quote(python)}\nargs = {json.dumps(args, ensure_ascii=False)}\n'
                         'startup_timeout_sec = 60\ntool_timeout_sec = 240\n')
    text += '\n[mcp_servers.context7]\nenabled = true\nurl = "https://mcp.context7.com/mcp"\n'
    text += '\n[mcp_servers.grep_app]\nenabled = true\ndefault_tools_approval_mode = "auto"\nurl = "https://mcp.grep.app"\nenabled_tools = ["searchGitHub"]\nstartup_timeout_sec = 60\ntool_timeout_sec = 60\n'
    return text


def generated_role_profiles(models):
    from role_profiles import role_tier
    result = {}
    for name in sorted(MANAGED_ROLES):
        model = models.get(role_tier(name))
        if model is None:
            continue
        profile = (ROOT / '.codex/agents' / (name + '.toml')).read_text(encoding='utf-8')
        profile, count = re.subn(r'^model[ \t]*=[^\r\n]*', lambda _: 'model = ' + json.dumps(model),
                                 profile, count=1, flags=re.MULTILINE)
        if not count or tomllib.loads(profile).get('model') != model:
            raise RuntimeError('Cannot apply model configuration for role: ' + name)
        content = profile.encode('utf-8')
        fingerprint = hashlib.sha256(content).hexdigest()
        result[name] = ('.local/workspace/role-models/' + name + '-' + fingerprint[:20] + '.toml', content)
    return result


def ensure_role_profiles(models, *, write=False):
    profiles = list(generated_role_profiles(models).values())
    if profiles and (ROOT / '.git').exists():
        tracked = git('ls-files', '--', *(name for name, _ in profiles))
        if tracked:
            raise RuntimeError('Refusing tracked host role profile: ' + tracked)
    for relative, content in profiles:
        path = host_target(relative)
        if path.exists():
            if path.read_bytes() != content:
                raise RuntimeError('Generated role profile changed: ' + relative)
        elif write:
            atomic_write(path, content)
        else:
            raise RuntimeError('Generated role profile missing; run setup: ' + relative)


def capability_status(catalog=None, required=False):
    from context_policy import settings
    path = Path(catalog) if catalog else Path(os.environ.get('CODEX_HOME', Path.home() / '.codex')) / 'models_cache.json'
    if not path.is_file():
        if required:
            raise RuntimeError('Local model capability catalog unavailable: ' + str(path))
        return {'status': 'UNKNOWN', 'reason': 'Local model capability catalog unavailable; no online authentication attempted'}
    try:
        settings(json.loads(path.read_text(encoding='utf-8')))
    except (OSError, ValueError, RuntimeError) as error:
        if catalog is not None or required:
            raise
        return {'status': 'UNVERIFIED_LOCAL_CATALOG', 'reason': str(error)}
    return {'status': 'VERIFIED_LOCAL_CATALOG', 'catalog': str(path),
            'limitation': 'Local catalog does not prove account access or loaded session settings'}


def remote_inventory():
    return {name: {'fetch': git('remote', 'get-url', '--all', name).splitlines(),
                   'push': git('remote', 'get-url', '--push', '--all', name).splitlines()}
            for name in git('remote').splitlines()}


def verify(catalog=None, require_capabilities=False):
    dist = standalone()
    p = {} if dist else repository_guard()
    result = validate()
    capability = capability_status(catalog, require_capabilities)
    ctx = json.loads(context_path().read_text(encoding='utf-8'))
    if (Path(ctx['core']).resolve() != ROOT.resolve() or ctx.get('standalone', False) != dist
            or any(ctx.get(key) != p.get(key) for key in ('expected_branch', 'baseline'))):
        raise RuntimeError('Host context is stale; run setup from the current toolkit root')
    for key in ['python', 'git_executable']:
        if not Path(ctx[key]).is_file():
            raise RuntimeError('Missing host executable: ' + key)
    if not Path(ctx['analysis_tools']).is_dir():
        raise RuntimeError('Analysis tools directory unavailable')
    if ctx.get('node') and not Path(ctx['node']).is_file():
        raise RuntimeError('Missing pinned Node executable; run setup')
    verify_host_targets(dist)
    config = ROOT / '.codex/config.toml'
    from role_profiles import DEFAULT_WORKER_MODELS, checked_model_overrides
    chat_language = ctx.get('chat_language', 'auto')
    models = checked_model_overrides(ctx.get('model_overrides', {}))
    ensure_role_profiles(models)
    if config.read_text(encoding='utf-8') != configuration(
            ctx['python'], ctx['analysis_tools'], ctx.get('node'), chat_language=chat_language, model_overrides=models):
        raise RuntimeError('Host config differs from project roles; regenerate with setup')
    return {'status': 'VERIFIED', 'core': str(ROOT), 'standalone': dist,
            'expected_branch': p.get('expected_branch'), 'baseline': p.get('baseline'),
            'baseline_kind': p.get('baseline_kind'), **result,
            'model_capabilities': capability, 'chat_language': chat_language,
            'worker_models': {**DEFAULT_WORKER_MODELS, **models}, 'model_overrides': models,
            'external_pack_required': False}


def host_target(relative, *, root=None):
    root = ROOT if root is None else root
    target = root / relative
    for path in [*reversed(target.parents), target]:
        if path == root or root not in path.parents:
            continue
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise RuntimeError('Host settings must not traverse links/reparse points: ' + str(path))
        if path == target and stat.S_ISREG(info.st_mode) and info.st_nlink != 1:
            raise RuntimeError('Host settings must not alias another file: ' + str(path))
    if not target.resolve().is_relative_to(root.resolve()):
        raise RuntimeError('Host settings escape the checkout: ' + relative)
    return target


def verify_host_targets(dist):
    # A ZIP distribution may have no .git directory. Its host files still
    # receive the same path, alias and existing-config checks as a clone.
    has_repository = not dist or (ROOT / '.git').exists()
    if has_repository and Path(git('rev-parse', '--show-toplevel')).resolve() != ROOT.resolve():
        raise RuntimeError('Unexpected toolkit repository root')
    for relative in (*HOST_FILES, TEMP_PROBE):
        host_target(relative)
        if has_repository:
            if git('ls-files', '--', relative):
                raise RuntimeError('Refusing tracked host file: ' + relative)
            try:
                git('check-ignore', '--', relative)
            except RuntimeError as error:
                raise RuntimeError('Host file must already be ignored by checkout rules: ' + relative) from error


def atomic_write(path, data):
    """Replace one complete generated file; preserve prior bytes on failure."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_directory = host_target('.local/workspace')
    temporary_directory.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=temporary_directory, prefix='.setup-', suffix='.tmp', delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def setup(analysis_tools, baseline=None, catalog=None, require_capabilities=False, *, chat_language=None,
          model_changes=None):
    dist = standalone()
    p = {}
    if dist:
        if baseline is not None:
            raise ValueError('The standalone DevKit has no source baseline. Select the source with session.py --source.')
    else:
        selection = project_settings()
        selection.update(baseline=baseline or selection.get('baseline') or git('rev-parse', 'HEAD'),
                         expected_branch=selection.get('expected_branch') or git('branch', '--show-current'))
        p = repository_guard(selection)
    validate()
    tools = analysis_tools.resolve()
    if not tools.is_dir():
        raise RuntimeError('Analysis tools directory unavailable')
    capability_status(catalog, require_capabilities)
    verify_host_targets(dist)
    if (ROOT / '.codex/config.toml').exists() and not context_path().is_file():
        raise RuntimeError('Existing local Codex config has no toolkit context; preserve it before setup')
    old = read_context()
    language = select_chat_language(chat_language, old)
    models = update_model_overrides(old, model_changes)
    ctx = {'schema': 1, 'core': str(ROOT), 'standalone': dist, 'chat_language': language,
           'model_overrides': models, 'git_executable': git_executable(), 'python': sys.executable, 'analysis_tools': str(tools),
           'node': shutil.which('node')}
    if not dist:
        ctx.update(baseline=p['baseline'], baseline_kind=p['baseline_kind'],
                   expected_branch=p['expected_branch'], remotes=remote_inventory())
    write_configuration(ctx, old)
    return verify(catalog, require_capabilities)


def update_model_overrides(old, changes):
    from role_profiles import checked_model_overrides
    models = checked_model_overrides(old.get('model_overrides', {}))
    for tier, value in (changes or {}).items():
        if value == 'default':
            models.pop(tier, None)
        elif value is not None:
            models[tier] = value
    return checked_model_overrides(models)


def select_chat_language(requested, context):
    from language_policy import CHAT_LANGUAGES
    if requested is None:
        if context:
            requested = context.get('chat_language', 'auto')
        elif sys.stdin.isatty():
            choices = ', '.join(CHAT_LANGUAGES)
            while True:
                try:
                    requested = input(f'Chat language ({choices}) [auto]: ').strip() or 'auto'
                except EOFError:
                    requested = 'auto'
                if requested in CHAT_LANGUAGES:
                    break
                print('Choose one of: ' + choices, file=sys.stderr)
        else:
            requested = 'auto'
    if requested not in CHAT_LANGUAGES:
        raise ValueError('Unsupported chat language: ' + str(requested))
    return requested


def read_context():
    return json.loads(context_path().read_text(encoding='utf-8')) if context_path().is_file() else {}


def chat_language(requested=None):
    verify_host_targets(standalone())
    ctx = read_context()
    if not ctx:
        raise RuntimeError('Run workspace.py setup before configuring the chat language')
    if Path(ctx['core']).resolve() != ROOT.resolve():
        raise RuntimeError('Host context belongs to another toolkit')
    selected = select_chat_language(requested, ctx)
    if requested is not None:
        write_configuration({**ctx, 'chat_language': selected}, ctx)
    return {'chat_language': selected, 'tooling_root': str(ROOT)}


def write_configuration(ctx, old):
    config = ROOT / '.codex/config.toml'
    from role_profiles import checked_model_overrides
    models = checked_model_overrides(ctx.get('model_overrides', {}))
    content = configuration(ctx['python'], ctx['analysis_tools'], ctx.get('node'),
                            chat_language=ctx.get('chat_language', 'auto'), model_overrides=models)
    if config.exists():
        if Path(old.get('core', '')).resolve() != ROOT.resolve():
            raise RuntimeError('Existing host context belongs to another checkout')
        digest = hashlib.sha256(config.read_bytes()).hexdigest()
        expected = old.get('generated_config_sha256')
        if not expected:
            prior = configuration(old['python'], old['analysis_tools'], old.get('node'),
                                  chat_language=old.get('chat_language', 'auto'),
                                  model_overrides=old.get('model_overrides', {}))
            expected = hashlib.sha256(prior.encode('utf-8')).hexdigest()
        permitted_previous = old.get('previous_generated_config_sha256')
        if digest not in (expected, permitted_previous):
            raise RuntimeError('Local Codex config was edited; preserve those edits before regeneration')
        ctx['previous_generated_config_sha256'] = digest
    ensure_role_profiles(models, write=True)
    ctx['generated_config_sha256'] = hashlib.sha256(content.encode('utf-8')).hexdigest()
    context_path().parent.mkdir(parents=True, exist_ok=True)
    config.parent.mkdir(parents=True, exist_ok=True)
    # The prior verified generated hash makes an interrupted pair recoverable:
    # a retry accepts only exact old/new generated bytes, never arbitrary edits.
    atomic_write(context_path(), (json.dumps(ctx, indent=2) + '\n').encode('utf-8'))
    atomic_write(config, content.encode('utf-8'))
    if 'previous_generated_config_sha256' in ctx:
        del ctx['previous_generated_config_sha256']
        atomic_write(context_path(), (json.dumps(ctx, indent=2) + '\n').encode('utf-8'))


if __name__ == '__main__':
    from language_policy import CHAT_LANGUAGES
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['setup', 'verify', 'validate', 'language'])
    parser.add_argument('--analysis-tools', type=Path)
    parser.add_argument('--baseline', help='Full selected comparison commit SHA; defaults to current HEAD')
    parser.add_argument('--catalog', type=Path, help='Read-only local model capability catalog')
    parser.add_argument('--require-capabilities', action='store_true', help='Fail if no local model catalog is available')
    parser.add_argument('--chat-language', choices=CHAT_LANGUAGES, help='Set the chat language during setup')
    parser.add_argument('--set', dest='language_setting', choices=CHAT_LANGUAGES,
                        help='Change the persisted language with the language command')
    for label, tier in (('worker', 'ordinary'), ('explore', 'explore'), ('deep', 'deep')):
        parser.add_argument('--' + label + '-model', dest=tier + '_model',
                            help='Set the ' + label + ' model during setup, or use default to restore it')
    args = parser.parse_args()
    model_changes = {tier: getattr(args, tier + '_model') for tier in ('ordinary', 'explore', 'deep')}
    if args.action != 'setup' and any(model_changes.values()):
        parser.error('Model selections apply to setup')
    if args.chat_language is not None and args.action != 'setup':
        parser.error('--chat-language is for setup; use language --set to change it later')
    if args.language_setting is not None and args.action != 'language':
        parser.error('--set is for the language command')
    try:
        if args.action == 'setup':
            if args.analysis_tools is None:
                parser.error('setup requires --analysis-tools')
            result = setup(args.analysis_tools, args.baseline, args.catalog, args.require_capabilities,
                           chat_language=args.chat_language, model_changes=model_changes)
        elif args.action == 'language':
            result = chat_language(args.language_setting)
        else:
            result = verify(args.catalog, args.require_capabilities) if args.action == 'verify' else validate()
        print(json.dumps(result))
    except (EOFError, OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        print('BLOCKED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
