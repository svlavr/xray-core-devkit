"""Explicit automatic model routing from the coordinator's scoped work packet."""
import json
from pathlib import Path

POLICY = Path(__file__).resolve().parents[1] / 'orchestration/models.json'


def resolve_assignment(task, root=None, *, host_models=None):
    from role_profiles import checked_model_overrides, select_profile
    policy_path = Path(root) / '.agents/orchestration/models.json' if root is not None else POLICY
    policy=json.loads(policy_path.read_text(encoding='utf-8'))
    # Resolve before even returning NEEDS_CONTEXT so unknown identities never pass admission.
    if any(key in task for key in ('model','effort','model_reasoning_effort')):
        raise ValueError('Explicit model/effort overrides are unsupported; select an approved task.preset')
    if 'preset' in task and 'role' not in task:raise ValueError('A model preset requires an explicit role')
    profile=select_profile(task['role'],root,task=task) if 'role' in task else None
    kind=task.get('kind')
    if kind not in ('explore','implement','review','deep'):
        raise ValueError('Choose a work kind: explore, implement, review, or deep')
    if task.get('blocker') in ('missing_input','access','environment','validation_not_run'):
        return {'action':'NEEDS_CONTEXT','reason':task['blocker']}
    overrides = checked_model_overrides({} if host_models is None else host_models)
    ordinary_model = overrides.get('ordinary', policy['review']['model'])
    explore_model = overrides.get('explore', policy['explore']['model'])
    deep_model = overrides.get('deep', policy['deep']['model'])
    previous = task.get('previous_model')
    unresolved = task.get('blocker') == 'unresolved_technical'
    explicit_deep = kind == 'deep' or bool(profile and profile['role'] == 'mu_deep_reviewer')
    # A host can choose one model for multiple tiers. In that case require an
    # explicit deep route before treating the shared name as an ordinary attempt.
    ordinary_attempt = previous == ordinary_model and (
        explicit_deep or previous not in (explore_model, deep_model, 'gpt-6.1-terra')
    )
    if profile and profile.get('preset') and previous is not None:
        raise ValueError('A model preset is an initial semantic selection, not an automatic retry or escalation')
    if unresolved and not ordinary_attempt:
        if previous in (explore_model, 'gpt-6.1-terra'):
            return {'action':'NEEDS_CONTEXT',
                    'reason':'Return bounded unresolved scope and observed evidence to the coordinator; no automatic model ladder',
                    'previous_model':previous,'scope':task.get('discriminator') or task.get('scope'),
                    'evidence':task.get('evidence',[])}
        if previous == deep_model:
            return {'action':'NEEDS_CONTEXT',
                    'reason':'The deep reviewer already examined this discriminator; obtain new evidence instead of repeating it'}
    if explicit_deep or ordinary_attempt and unresolved:
        if not unresolved or not ordinary_attempt or not task.get('discriminator') or not task.get('evidence'):
            raise ValueError('Deep review requires a named unresolved discriminator and evidence from the ordinary worker model')
        if profile and profile['role'] != 'mu_deep_reviewer':
            raise ValueError('Select mu_deep_reviewer explicitly for a named-role deep escalation')
        route='deep'
    elif profile:
        if profile['model']==policy['explore']['model']:
            route='explore'
        else:
            route='implement' if kind=='implement' else 'review'
    elif kind=='explore' and task.get('bounded') is True and not task.get('cross_owner') and not unresolved:
        route='explore'
    elif kind=='implement':
        route='implement'
    else:
        route='review'
    return {'action':'DISPATCH','route':route,**policy[route],**(profile or {})}


def select_route(task, root=None):
    """Compatibility entrypoint; no-role callers retain their generic kind policy."""
    return resolve_assignment(task, root)


def validate_models(config):
    """Astra is allowed only in the single city-scoped deep-adviser pool."""
    policy=json.loads(POLICY.read_text())
    default=config.get('providers',{}).get(config.get('workspace',{}).get('provider'),{}).get('option_defaults',{})
    if default.get('model')!=policy['implement']['model'] or default.get('effort')!='high':
        raise RuntimeError('Worker default must be explicit Sol 6.2 High, never inherited Astra')
    deep_count=0
    for agent in config.get('agent',[]):
        if agent.get('start_command'):
            if agent.get('name')=='control-dispatcher' and agent.get('process_names')==['gc']:
                continue
            raise RuntimeError('Custom agent start command needs a model audit: '+agent['name'])
        provider=agent.get('provider') or config['workspace'].get('provider')
        spec=config.get('providers',{}).get(provider,{})
        options={**spec.get('option_defaults',{}),**agent.get('option_defaults',{})}
        model=options.get('model');effort=options.get('effort')
        if model not in {r['model'] for r in policy.values()} or effort!='high':
            raise RuntimeError('Unpinned/unsupported agent model or effort: '+agent['name'])
        if model=='gpt-6.2-astra' and (agent['name']!='mu-deep' or agent.get('dir')
                                   or agent.get('max_active_sessions')!=1):
            raise RuntimeError('Astra may only run in the single city-scoped mu-deep pool')
        if model=='gpt-6.2-astra':
            deep_count+=1
            if deep_count>1:
                raise RuntimeError('Only one city-scoped Astra pool is permitted')
        limit=agent.get('max_active_sessions',1)
        if not isinstance(limit,int) or isinstance(limit,bool) or not 1<=limit<=23:
            raise RuntimeError('Agent pool capacity must be bounded to 1..23: '+agent['name'])
    return True
