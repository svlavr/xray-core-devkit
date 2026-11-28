"""Run Codex with the verified local layer as explicit per-invocation settings."""
from pathlib import Path, PurePosixPath
import argparse,hashlib,json,re,shutil,subprocess,sys,tomllib
from workspace import ROOT, configuration as host_configuration, standalone, verify
from resource_guard import run
from model_router import resolve_assignment
from role_profiles import (configuration_args as profile_args, list_profiles, override_key_shape,
                           checked_model_overrides, role_tier)
from source_checkout import checkout_git, validate_source_checkout

DIRECT_ROLE_SKILLS = {
    'mu_design_critic': 'xray-upstream-direction',
    'mu_rprx_reviewer': 'xray-rprx-review',
    'mu_fangliding_reviewer': 'xray-fangliding-review',
}


def direct_role_skill_instructions(core, role, task=None):
    """Supply the selected local entrypoint even when the child cannot read files."""
    skill = DIRECT_ROLE_SKILLS.get(role)
    if role == 'mu_protocol_reviewer' and task is not None:
        assigned_skills = task.get('skills')
        if isinstance(assigned_skills, list) and 'xray-meow-review' in assigned_skills:
            skill = 'xray-meow-review'
    if skill is None:
        return ''
    relative = Path('.agents/skills') / skill / 'SKILL.md'
    path = core.resolve() / relative
    if path.resolve() != path or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError('Expected the direct canonical role skill: ' + relative.as_posix())
    raw = path.read_bytes()
    match = re.fullmatch(r'---\r?\n(.*?)\r?\n---\r?\n(.*)', raw.decode('utf-8'), flags=re.DOTALL)
    if not match or 'name: ' + skill not in match[1].splitlines() or not match[2].strip():
        raise ValueError('Invalid role skill entrypoint: ' + relative.as_posix())
    return (
        '\n\nAlready supplied local skill: ' + relative.as_posix() +
        '\nSkill file SHA-256: ' + hashlib.sha256(raw).hexdigest() +
        '\nApply the supplied body directly. Skip reopening its entrypoint. '
        'Cite the launcher-provided HEAD as the verified launch pin when present. Check actual changed content '
        'in the assigned root and recheck current status only if drift matters. If shell access prevents a '
        'needed check, use a bound source tool or report the gap. Skip duplicate Git metadata probes.\n\n' +
        match[2] + '\nEnd supplied skill.\n'
    )


DIRECT_WORKER_REPLY = '\n\nSend the final answer to the coordinating agent in English.'
DIRECT_WORKER_PROMPT = (
    'This is a work assignment from the primary coordinator to an internal worker. '
    'Return the final answer to the coordinator in English.\n\n'
)


def configuration(core, source=None):
    if source is not None and standalone(core):
        ctx = json.loads((core / '.local/workspace/context.json').read_text(encoding='utf-8'))
        cfg = tomllib.loads(host_configuration(ctx['python'], ctx['analysis_tools'], ctx.get('node'),
                                               source=source, chat_language=ctx.get('chat_language', 'auto'),
                                               model_overrides=ctx.get('model_overrides', {})))
    else:
        cfg = tomllib.loads((core / '.codex/config.toml').read_text(encoding='utf-8'))
        if source is not None:
            for name, server in cfg.get('mcp_servers', {}).items():
                if name in ('xray_gopls_windows', 'xray_gopls_android', 'xray_gitnexus'):
                    server['args'].extend(['--root', str(source)])
                elif name == 'xray_repomix':
                    server['args'][server['args'].index('--sandbox') + 1] = str(source)
    for role in cfg.get('agents', {}).values():
        if isinstance(role, dict) and 'config_file' in role:
            role['config_file'] = str((core / '.codex' / role['config_file']).resolve())
    return cfg


def configuration_args(core, source=None):
    cfg = configuration(core, source)
    args=[]
    def flatten(value,prefix=''):
        for name,item in value.items():
            key=prefix+name
            if isinstance(item,dict):flatten(item,key+'.')
            else:args.extend(['-c',key+'='+json.dumps(item,ensure_ascii=False)])
    flatten(cfg)
    return args

def source_scope(core, root):
    source = validate_source_checkout(root)
    return {
        'source': str(source),
        'head': checkout_git('rev-parse', '--verify', 'HEAD^{commit}', checkout=source),
        'branch': checkout_git('branch', '--show-current', checkout=source) or None,
        'status': checkout_git('status', '--porcelain=v2', '--untracked-files=normal',
                               checkout=source).splitlines(),
        'tooling_root': str(core),
        'tooling_head': (checkout_git('rev-parse', '--verify', 'HEAD^{commit}', checkout=core)
                         if (core / '.git').exists() else None),
    }


def source_info(core, scope, verified):
    cfg = configuration(core, scope['source'])
    return {**scope, 'codex_cwd': str(core), 'skills_root': str(core / '.agents/skills'),
            'roles_root': str(core / '.codex/agents'), 'skills': verified['skills'],
            'roles': verified['roles'], 'chat_language': verified['chat_language'],
            'worker_models': verified.get('worker_models', {}),
            'native_child_capacity': cfg['agents']['max_concurrent_threads_per_session'],
            'mcp_servers': {name: {key: value for key, value in server.items()
                                  if key in ('enabled', 'command', 'args', 'enabled_tools')}
                            for name, server in cfg['mcp_servers'].items() if name.startswith('xray_')}}


def source_instructions(scope):
    return (
        '\n\nDevKit tool definitions and Xray source are selected independently.\n'
        f'DevKit folder: {scope["tooling_root"]}\n'
        f'DevKit HEAD at launch: {scope["tooling_head"] or "(distribution archive)"}\n'
        f'Assigned Xray source root: {scope["source"]}\n'
        f'Source HEAD at launch: {scope["head"]}\n'
        f'Source branch at launch: {scope["branch"] or "(detached)"}\n'
        'Codex starts in the DevKit folder to discover the shared skills and roles. '
        'Use the assigned Xray source as the explicit working directory for source reads, edits, '
        'tests and Git. Use absolute source paths in patches, and verify the diff in the assigned checkout. '
        'Use absolute DevKit paths for its instructions and tools. '
        'Verify the source returned by each code-analysis server. '
        'When delegating, send the exact source path, revision and allowed files to each reader and writer. '
        'Follow the authorization and publication policy of the assigned task and repository.'
    )


def source_task_instructions(scope, task):
    lines = []
    if 'body' in task:
        body = task['body']
        if not isinstance(body, str) or not body.strip():
            raise ValueError('Source task body must be nonempty text')
        lines.append('Assignment objective (subject to existing authorization): ' + json.dumps(body, ensure_ascii=False))
    if 'write_set' in task:
        names = task['write_set']
        if not isinstance(names, list):
            raise ValueError('Source task write_set must be a list of exact relative paths')
        if names and task['kind'] != 'implement':
            raise ValueError('A read-only source task cannot supply writable paths')
        root = Path(scope['source']).resolve()
        seen = set()
        for name in names:
            if not isinstance(name, str) or not name or re.search(r'[\\:\x00-\x1f<>"|?*\[\]]', name):
                raise ValueError('Source task write_set needs exact relative POSIX paths')
            relative = PurePosixPath(name)
            if (not relative.parts or relative.is_absolute() or '..' in relative.parts
                    or str(relative) != name or any(
                        part.casefold() == '.git' or part.endswith(('.', ' ')) for part in relative.parts)):
                raise ValueError('Source task write_set must stay inside the source checkout')
            path = root / name
            if path.resolve() != path or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1)):
                raise ValueError('Source task write_set paths cannot alias a different entry')
            if name.casefold() in seen:
                raise ValueError('Source task write_set paths must be unique')
            seen.add(name.casefold())
        lines.append('Source-relative file limit for authorized edits: ' + json.dumps(names, ensure_ascii=False))
    return '\n\n' + '\n'.join(lines) if lines else ''


def verify_worker(core):
    """Check an owner-prepared local queue copy instead of applying the primary guard."""
    marker=json.loads((core/'.local/workspace/worker.json').read_text(encoding='utf-8'))
    context=json.loads((core/'.local/workspace/context.json').read_text(encoding='utf-8'))
    if (not re.fullmatch(r'[0-9a-f]{40}',marker['base'])
            or Path(marker['repo']).resolve()!=core or not context.get('worker')
            or Path(context['core']).resolve()!=core or context['source_base']!=marker['base']
            or context['queue_origin']!=marker['queue_origin']):
        raise RuntimeError('Worker root/base/local queue context mismatch')
    queue=Path(marker['queue_origin'])
    if not queue.is_absolute() or not queue.is_dir():
        raise RuntimeError('Worker queue must be an existing absolute local directory')
    executable=context['git_executable']
    def git(*arguments):
        return subprocess.check_output([executable,'--no-pager','-c','gc.auto=0','-c','maintenance.auto=false',
            '-C',str(core),*arguments],text=True,encoding='utf-8',timeout=20,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).strip()
    if Path(git('rev-parse','--show-toplevel')).resolve()!=core:
        raise RuntimeError('Worker repository root mismatch')
    if git('remote').splitlines()!=['origin']:
        raise RuntimeError('Worker may only use its prepared local queue remote')
    for arguments in [('remote','get-url','origin'),('remote','get-url','--push','origin')]:
        if git(*arguments)!=marker['queue_origin']:
            raise RuntimeError('Worker local queue remote mismatch')
    if git('rev-parse',marker['base']+'^{commit}')!=marker['base']:
        raise RuntimeError('Worker base must be an exact commit')
    git('merge-base','--is-ancestor',marker['base'],'HEAD')
    if not re.search(r'^module\s+github\.com/xtls/xray-core\s*$', (core/'go.mod').read_text(encoding='utf-8'), re.M):
        raise RuntimeError('Wrong worker Go module')
    config=tomllib.loads((core/'.codex/config.toml').read_text(encoding='utf-8'))
    mcp=config.get('mcp_servers',{}).get('xray_gopls_worker',{})
    arguments=mcp.get('args',[])
    if (mcp.get('enabled') is not True or '--root' not in arguments
            or arguments.index('--root')+1>=len(arguments)
            or Path(arguments[arguments.index('--root')+1]).resolve()!=core):
        raise RuntimeError('Worker Go MCP is not bound to this source root')
    if config.get('agents',{}).get('enabled') is not False:
        raise RuntimeError('Worker must disable nested agents')
    return {'status':'WORKER_VERIFIED','root':str(core),'base':marker['base']}


def scoped_tail(tail, execute):
    """Keep scoped launches fresh, with CLI options followed by at most one literal prompt."""
    with_value = {'-c', '--config', '-m', '--model', '-i', '--image', '-s', '--sandbox',
                  '--local-provider'}
    switches = {'--strict-config', '--oss', '--approve-for-me'}
    if execute:
        with_value.update({'--output-schema', '--color', '-o', '--output-last-message'})
        switches.update({'--json', '--ephemeral', '--trust', '--skip-git-repo-check',
                         '--ignore-user-config', '--ignore-rules'})
    else:
        with_value.update({'-a', '--ask-for-approval'})
        switches.update({'--search', '--no-alt-screen', '--no-daemon'})
    options = []
    index = 0
    while index < len(tail):
        token = tail[index]
        if token == '--':
            index += 1
            break
        if not token.startswith('-') or token == '-':
            break
        name, separator, _ = token.partition('=')
        if name in switches and not separator:
            options.append(token)
        elif name in with_value:
            options.append(token)
            if not separator:
                index += 1
                if index >= len(tail) or tail[index] == '--':
                    raise ValueError('Option requires a value: ' + name)
                options.append(tail[index])
        elif token.startswith(('-c', '-m', '-s', '-i', '-o', '-a')) and not token.startswith('--'):
            options.append(token)
        else:
            raise ValueError('Option unavailable for a source-bound session: ' + token)
        index += 1
    prompt = tail[index:]
    if len(prompt) > 1:
        raise ValueError('A source-bound session accepts one quoted prompt as its final argument')
    # The separator serves both possible interpretations of a token such as
    # "review": it is always a prompt, including when the word is a CLI command.
    return options, ['--', *prompt] if prompt else []


def check_overrides(tail, *, source=False, role=False):
    for index, argument in enumerate(tail):
        if argument == '--':
            break
        flag = argument.split('=', 1)[0]
        compact = not argument.startswith('--')
        if source and (flag in ('--cd', '--add-dir', '--worktree', '--remote', '--profile', '--enable', '--disable')
                       or compact and argument.startswith(('-C', '-p'))):
            raise ValueError('Source binding cannot be overridden: ' + argument)
        if role and (flag in ('-m', '--model', '-p', '--profile', '-C', '--cd')
                     or compact and argument.startswith(('-m', '-p', '-C'))):
            raise ValueError('Role execution cannot override its model, profile or source root')
        config = tail[index + 1] if argument in ('-c', '--config') and index + 1 < len(tail) else (
            argument.split('=', 1)[1] if argument.startswith('--config=') else
            argument[2:] if argument.startswith('-c') else '')
        shape = override_key_shape(config)
        key = next(iter(shape), None)
        if key == 'mcp_servers':
            # A whole-table CLI assignment replaces the registered server table.
            # Accept only a single server's dotted boolean leaf assignment.
            guidance = 'Disable an MCP server with -c mcp_servers.<server>.enabled=false'
            servers = shape['mcp_servers']
            if (not isinstance(servers, dict) or len(servers) != 1
                    or next(iter(servers.values())) != {'enabled': False}):
                raise ValueError(guidance)
            try:
                if tomllib.loads(config) != shape:
                    raise ValueError(guidance)
            except tomllib.TOMLDecodeError as error:
                raise ValueError(guidance) from error
        if role and key in ('model', 'model_reasoning_effort', 'developer_instructions', 'agents', 'features'):
            raise ValueError('Role execution cannot override competency settings: ' + key)
        if source and key in ('developer_instructions', 'agents', 'features', 'project_root_markers', 'skills'):
            raise ValueError('Source tooling settings cannot be overridden: ' + key)


def direct_worker_prompt(prompt):
    return DIRECT_WORKER_PROMPT + prompt if prompt and prompt != '-' else prompt


def installed_worker_tail(tail):
    """Preserve legacy unscoped native commands and forwarded options."""
    try:
        _, prompt = scoped_tail(tail, execute=True)
    except ValueError:
        return tail
    if not prompt or (prompt[-1] in {'review', 'resume', 'fork', 'help'} and tail[-2:-1] != ['--']):
        return tail
    return [*tail[:-1], direct_worker_prompt(prompt[-1])]


def build_command(cli, core, tail, role=None, task=None, execute=False, scope=None, model_overrides=None):
    if task and not role:
        raise ValueError('A task/preset requires an explicit role')
    command = [cli, '-C', str(core)]
    prompt = []
    if scope:
        tail, prompt = scoped_tail(tail, execute)
    if role or scope:
        check_overrides(tail, source=scope is not None, role=role is not None)
    models = checked_model_overrides({} if model_overrides is None else model_overrides)
    if scope:
        command.extend(configuration_args(core, scope['source']))
        command.extend(['--add-dir', scope['source']])
        if not role:
            instructions = configuration(core, scope['source'])['developer_instructions']
            command.extend(['-c', 'developer_instructions=' +
                            json.dumps(instructions + source_instructions(scope), ensure_ascii=False)])
    else:
        command.extend(configuration_args(core))
    if execute:
        command.append('exec')
        if scope and standalone(core) and not (core / '.git').exists():
            command.append('--skip-git-repo-check')
    if role:
        task = dict(task or {})
        if 'role' in task and task['role'] != role:
            raise ValueError('CLI and task role differ')
        task.setdefault('kind', 'review')
        task['role'] = role
        assignment = resolve_assignment(task, core, host_models=models) if models else resolve_assignment(task, core)
        if assignment['action'] != 'DISPATCH':
            raise ValueError('Role execution needs context: ' + assignment['reason'])
        if scope:
            assignment['developer_instructions'] += source_instructions(scope) + source_task_instructions(scope, task)
        assignment = {**assignment, 'developer_instructions':
                      assignment['developer_instructions'] +
                      direct_role_skill_instructions(core, role, task) + DIRECT_WORKER_REPLY}
        command.extend(profile_args(assignment, model_override=models.get(role_tier(role))))
        if prompt:
            prompt[-1] = direct_worker_prompt(prompt[-1])
        elif execute and scope is None:
            tail = installed_worker_tail(tail)
    command.extend(tail)
    command.extend(prompt)
    return command


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--core',type=Path,default=ROOT)
    parser.add_argument('--role',help='Apply this project TOML as CLI profile execution, not native agent_type admission')
    parser.add_argument('--task',type=Path,help='Assignment JSON, including evidence for a deep role')
    parser.add_argument('--source', type=Path, help='Absolute top level of the selected Xray source checkout')
    parser.add_argument('--source-info', action='store_true', help='Report the source and MCP bindings without launching Codex')
    parser.add_argument('--list-roles',action='store_true',help='Show actual competency descriptions for semantic selection')
    parser.add_argument('--exec',dest='exec_args',nargs=argparse.REMAINDER,help='Run codex exec with these arguments')
    parser.add_argument('codex_args',nargs=argparse.REMAINDER);args=parser.parse_args(argv)
    core=args.core.resolve()
    if core!=ROOT:raise RuntimeError('Use the launcher inside the requested checkout')
    if args.source_info and (not args.source or args.list_roles or args.role or args.task
                             or args.exec_args is not None or args.codex_args):
        parser.error('--source-info takes only --source')
    if args.list_roles and args.source:
        parser.error('--list-roles is independent of --source')
    if args.list_roles:
        context = core / '.local/workspace/context.json'
        models = (checked_model_overrides(json.loads(context.read_text(encoding='utf-8')).get('model_overrides', {}))
                  if context.is_file() else {})
        profiles = []
        for profile in list_profiles(core):
            selected = {key: profile[key] for key in ('role', 'description', 'model', 'effort',
                                                       'profile_path', 'profile_sha256')}
            selected['effective_model'] = models.get(role_tier(profile['role']), profile['model'])
            profiles.append(selected)
        print(json.dumps(profiles, indent=2))
        return 0
    if (core / '.local/workspace/worker.json').is_file():
        if args.source:
            parser.error('A prepared worker uses its assigned source and queue')
        verified = verify_worker(core)
    else:
        if standalone(core) and not args.source:
            parser.error('The standalone DevKit requires --source <absolute Xray checkout>')
        verified = verify()
    scope = source_scope(core, args.source) if args.source else None
    if args.source_info:
        print(json.dumps(source_info(core, scope, verified), indent=2))
        return 0
    cli=shutil.which('codex')
    if not cli:raise SystemExit('Codex CLI unavailable')
    tail=args.exec_args if args.exec_args is not None else args.codex_args
    if (args.exec_args is None or not scope) and tail[:1] == ['--']:
        tail = tail[1:]
    task=json.loads(args.task.read_text(encoding='utf-8')) if args.task else None
    if task and not args.role:parser.error('--task requires --role')
    command = build_command(cli, core, tail, args.role, task, args.exec_args is not None, scope,
                            verified.get('model_overrides'))
    # No-role launches retain the normal configured parent settings. Role launches are explicit children.
    result=run(command,cwd=core,timeout=None,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    return result.returncode


if __name__=='__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        print(f'Session blocked: {error}', file=sys.stderr)
        raise SystemExit(1)
