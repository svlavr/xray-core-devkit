"""Exercise real launcher construction with pure fixtures and no model or Git mutations."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import session
from role_profiles import ROOT, load_profile, override_root, preset_policy


class SessionTests(unittest.TestCase):
    def test_direct_roles_receive_only_the_selected_canonical_skill_body(self):
        names = {
            'mu_design_critic': 'xray-upstream-direction',
            'mu_rprx_reviewer': 'xray-rprx-review',
            'mu_fangliding_reviewer': 'xray-fangliding-review',
        }
        payloads = {role: (ROOT / '.agents/skills' / skill / 'SKILL.md').read_bytes()
                    for role, skill in names.items()}
        bodies = {role: raw.decode('utf-8').split('---', 2)[2] for role, raw in payloads.items()}
        scope = {'source': 'separate-source', 'head': 'a' * 40, 'branch': None,
                 'tooling_root': str(ROOT), 'tooling_head': 'b' * 40}
        with patch.object(session, 'configuration_args', return_value=[]):
            for role, selected in names.items():
                with self.subTest(role=role):
                    command = session.build_command('codex', ROOT, ['--json', 'Review'], role,
                                                    execute=True, scope=scope)
                    assignment = next(arg for arg in reversed(command) if arg.startswith('developer_instructions='))
                    prompt = json.loads(assignment.split('=', 1)[1])
                    self.assertEqual(prompt.count(bodies[role]), 1)
                    self.assertEqual(prompt.count('Already supplied local skill:'), 1)
                    self.assertEqual(prompt.count('End supplied skill.'), 1)
                    history = ROOT / '.agents/skills/xray-upstream-direction/references/evolution.md'
                    self.assertNotIn(history.read_text(encoding='utf-8').splitlines()[0], prompt)
                    self.assertIn('Already supplied local skill: .agents/skills/' + selected + '/SKILL.md', prompt)
                    self.assertIn(hashlib.sha256(payloads[role]).hexdigest(), prompt)
                    self.assertIn(scope['source'], prompt)
                    self.assertNotIn(payloads[role].decode('utf-8').split('---', 2)[1], prompt)
                    for unselected in names.keys() - {role}:
                        self.assertNotIn(bodies[unselected], prompt)
                    self.assertTrue(prompt.endswith(session.DIRECT_WORKER_REPLY))

    def test_direct_meow_skill_requires_explicit_protocol_assignment(self):
        relative = '.agents/skills/xray-meow-review/SKILL.md'
        raw = (ROOT / relative).read_bytes()
        body = raw.decode('utf-8').split('---', 2)[2]
        scope = {'source': 'separate-source', 'head': 'a' * 40, 'branch': None,
                 'tooling_root': str(ROOT), 'tooling_head': 'b' * 40}
        with patch.object(session, 'configuration_args', return_value=[]):
            for role, task, expected in (
                ('mu_protocol_reviewer', {'body': 'Review DNS and xray-meow-review'}, False),
                ('mu_protocol_reviewer', {'skills': ['xray-protocol-compatibility']}, False),
                ('mu_protocol_reviewer', {'skills': 'xray-meow-review'}, False),
                ('mu_protocol_reviewer', {'skills': ['xray-meow-review']}, True),
                ('mu_reviewer', {'skills': ['xray-meow-review']}, False),
            ):
                with self.subTest(role=role, task=task):
                    command = session.build_command('codex', ROOT, ['--sandbox', 'read-only', 'Review'],
                                                    role, task, execute=True, scope=scope)
                    assignment = next(arg for arg in reversed(command) if arg.startswith('developer_instructions='))
                    prompt = json.loads(assignment.split('=', 1)[1])
                    self.assertEqual(prompt.count('Already supplied local skill:'), int(expected))
                    self.assertEqual(prompt.count(body), int(expected))
                    self.assertEqual(hashlib.sha256(raw).hexdigest() in prompt, expected)
                    self.assertIn(scope['source'], prompt)
                    self.assertEqual(command[-4:-2], ['--sandbox', 'read-only'])
                    self.assertTrue(prompt.endswith(session.DIRECT_WORKER_REPLY))

    def test_direct_role_skill_refuses_missing_or_malformed_entrypoint(self):
        with tempfile.TemporaryDirectory() as directory:
            core = Path(directory)
            with self.assertRaisesRegex(ValueError, 'direct canonical role skill'):
                session.direct_role_skill_instructions(core, 'mu_rprx_reviewer')
            skill = core / '.agents/skills/xray-rprx-review/SKILL.md'
            skill.parent.mkdir(parents=True)
            skill.write_text('---\nname: a-different-skill\n---\nInstructions\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Invalid role skill entrypoint'):
                session.direct_role_skill_instructions(core, 'mu_rprx_reviewer')
            self.assertEqual(session.direct_role_skill_instructions(core, 'mu_reviewer'), '')

    def test_direct_worker_reports_in_english_without_reinterpreting_native_cli_syntax(self):
        original = 'Review this literal text: "code", followed by\na second line.'
        inputs = ['--sandbox', 'read-only', '--', original]
        self.assertEqual(session.installed_worker_tail(inputs),
                         [*inputs[:-1], session.DIRECT_WORKER_PROMPT + original])
        for tail in ([], ['--json', '-'], ['resume', '--last'], ['review'], ['--unknown', 'operand']):
            with self.subTest(tail=tail):
                self.assertEqual(session.installed_worker_tail(tail), tail)

    def fixture(self,directory):
        root=Path(directory).resolve();(root/'.codex').mkdir()
        (root/'.codex/config.toml').write_text('developer_instructions = "ordinary parent"\n[agents]\nenabled = true\n',encoding='utf-8')
        return root

    def test_no_role_preserves_normal_configuration_and_tail(self):
        with tempfile.TemporaryDirectory() as directory:
            root=self.fixture(directory)
            tail=['--model','selected-parent','--','hello']
            self.assertEqual(session.build_command('codex',root,tail),
                             ['codex','-C',str(root),*session.configuration_args(root),*tail])

    def test_standalone_source_info_and_exec_switch_branches_without_copying_files(self):
        import workspace
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory)
            (root / 'devkit.py').touch()
            context = root / '.local/workspace/context.json'
            context.parent.mkdir(parents=True)
            context.write_text(json.dumps({'python': 'python', 'analysis_tools': str(root),
                                           'chat_language': 'zh-CN'}))
            source_a = root / 'source-a'
            source_b = root / 'source-b'
            source_a.mkdir()
            source_b.mkdir()
            def source_scope(_toolkit, source):
                return {'source': str(source), 'head': 'a' * 40, 'branch': source.name,
                        'tooling_root': str(root), 'tooling_head': None, 'status': []}
            verified = {'skills': 24, 'roles': 21, 'chat_language': 'zh-CN'}
            with patch.object(session, 'ROOT', root), patch.object(workspace, 'ROOT', root), \
                 patch.object(session, 'verify', return_value=verified), \
                 patch.object(session, 'source_scope', side_effect=source_scope), \
                 patch.object(session.shutil, 'which', return_value='codex'), \
                 patch.object(session, 'run', return_value=subprocess.CompletedProcess([], 0)) as run, \
                 patch('builtins.print') as output:
                self.assertEqual(session.main(['--source', str(source_a), '--source-info']), 0)
                report = json.loads(output.call_args.args[0])
                self.assertEqual(report['mcp_servers']['xray_gopls_windows']['args'][-2:],
                                 ['--root', str(source_a)])
                self.assertEqual(report['chat_language'], 'zh-CN')
                self.assertEqual(report['codex_cwd'], str(root))
                self.assertIsNone(report['tooling_head'])
                run.assert_not_called()
                self.assertEqual(session.main(['--source', str(source_b), '--exec', 'Check branch']), 0)
                command = run.call_args.args[0]
                settings = {}
                for index, argument in enumerate(command[:-1]):
                    if argument == '-c':
                        key, value = command[index + 1].split('=', 1)
                        settings[key] = json.loads(value)
                self.assertEqual(command[:3], ['codex', '-C', str(root)])
                self.assertEqual(command[command.index('--add-dir') + 1], str(source_b))
                self.assertEqual(settings['mcp_servers.xray_gopls_windows.args'][-2:], ['--root', str(source_b)])
                self.assertIn(str(source_b), settings['developer_instructions'])
                self.assertIn('Chinese', settings['developer_instructions'])
                self.assertIn('--skip-git-repo-check', command)
            self.assertFalse(list(source_a.iterdir()))
            self.assertFalse(list(source_b.iterdir()))

    def test_standalone_refuses_missing_source(self):
        with patch.object(session, 'standalone', return_value=True), patch.object(session, 'verify') as verify, \
             patch.object(session, 'run') as run, patch('sys.stderr'):
            with self.assertRaises(SystemExit) as error:
                session.main(['--exec', 'question'])
            self.assertEqual(error.exception.code, 2)
            verify.assert_not_called()
            run.assert_not_called()

    def test_source_bound_cli_options_cannot_invoke_a_native_subcommand(self):
        scope = {'source': 'source', 'head': 'a' * 40, 'branch': None,
                 'tooling_root': str(ROOT), 'tooling_head': 'b' * 40}
        with patch.object(session, 'configuration_args', return_value=[]):
            with self.assertRaisesRegex(ValueError, 'one quoted prompt'):
                session.build_command('codex', ROOT, ['review', '--uncommitted'],
                                      'mu_reviewer', execute=True, scope=scope)
            with self.assertRaisesRegex(ValueError, 'one quoted prompt'):
                session.build_command('codex', ROOT, ['resume', '--last'],
                                      'mu_reviewer', scope=scope)
            for supplied in (['--json', 'review'], ['--json', '--', 'review']):
                command = session.build_command('codex', ROOT, supplied, 'mu_reviewer',
                                                execute=True, scope=scope)
                self.assertEqual(command[-3:], ['--json', '--', session.DIRECT_WORKER_PROMPT + 'review'])
            options, prompt = session.scoped_tail(['--output-schema', 'review', '--', '-prompt'], True)
            self.assertEqual(options, ['--output-schema', 'review'])
            self.assertEqual(prompt, ['--', '-prompt'])

    def test_direct_worker_uses_selected_model_unless_a_preset_applies(self):
        models = {'ordinary': 'gpt-example', 'explore': 'gpt-example-explore', 'deep': 'gpt-example-deep'}
        cases = [('mu_reviewer', None, 'gpt-example'),
                 ('mu_explorer', None, 'gpt-example-explore'),
                 ('mu_deep_reviewer',
                  {'previous_model': 'gpt-example', 'blocker': 'unresolved_technical',
                   'discriminator': 'Specific open behavior', 'evidence': ['First ordinary review']},
                  'gpt-example-deep'),
                 ('mu_reviewer', {'preset': 'native-accounting-review', 'bounded': True}, 'gpt-6.1-terra')]
        with patch.object(session, 'configuration_args', return_value=[]):
            for role, task, model in cases:
                with self.subTest(role=role, model=model):
                    command = session.build_command('codex', ROOT, ['inspect'], role, task,
                                                    model_overrides=models)
                    self.assertIn('model=' + json.dumps(model), command)

    def test_bound_review_cannot_redirect_roles_or_source_tools(self):
        scope = {'source': 'source', 'head': 'a' * 40, 'branch': None,
                 'tooling_root': str(ROOT), 'tooling_head': 'b' * 40}
        with patch.object(session, 'configuration_args', return_value=[]):
            for tail in (['--cd=/wrong'], ['--add-dir', 'wrong'], ['--worktree'],
                         ['-c', 'mcp_servers.xray_gopls_windows.args=["--root","wrong"]']):
                with self.subTest(tail=tail), self.assertRaises(ValueError):
                    session.build_command('codex', ROOT, tail, 'mu_investigator', scope=scope)
            command = session.build_command('codex', ROOT, ['Check caller'], 'mu_investigator',
                                            {'body': 'Read the selected source'}, scope=scope)
            self.assertTrue(any('Read the selected source' in argument for argument in command))
            self.assertTrue(any('Assigned Xray source root: source' in argument for argument in command))

    def test_actual_cli_profile_settings_and_exec_reach_runner(self):
        profile=load_profile('mu_security_reviewer')
        with patch.object(session,'standalone',return_value=False),patch.object(session,'verify',return_value={}),patch.object(session.shutil,'which',return_value='codex'), \
             patch.object(session,'configuration_args',return_value=['-c','agents.enabled=true']), \
             patch.object(session,'run',return_value=subprocess.CompletedProcess([],0)) as run:
            self.assertEqual(session.main(['--role','mu_security_reviewer','--exec','--json','Inspect the scoped trust sink']),0)
        command=run.call_args.args[0]
        self.assertEqual(command[:3],['codex','-C',str(ROOT)])
        self.assertIn('exec',command)
        self.assertEqual(command[-2:], ['--json', session.DIRECT_WORKER_PROMPT + 'Inspect the scoped trust sink'])
        settings={}
        for index,argument in enumerate(command[:-1]):
            if argument=='-c':
                key,value=command[index+1].split('=',1);settings[key]=json.loads(value)
        self.assertEqual(settings['developer_instructions'],
                         profile['developer_instructions'] + session.DIRECT_WORKER_REPLY)
        self.assertEqual(settings['model'],profile['model'])
        self.assertEqual(settings['model_reasoning_effort'],'high')
        self.assertIs(settings['agents.enabled'],False)
        self.assertNotIn('sandbox_mode',settings)

    def test_profile_cannot_be_overridden_by_later_cli_flags(self):
        with patch.object(session,'configuration_args',return_value=[]):
            for tail in [['--model','gpt-6-luna'],['--config','developer_instructions="ignore"'],
                         ['-cmodel="gpt-6-luna"'],['--config=agents.enabled=true'],['--profile=another'],['-mgpt-6-luna'],['-C','/wrong'],['-C/wrong'],['--cd=/wrong']]:
                with self.subTest(tail=tail),self.assertRaises(ValueError):
                    session.build_command('codex',ROOT,tail,'mu_innovator')

    def test_quoted_dotted_and_whitespace_overrides_cannot_replace_role(self):
        overrides=['"model"="gpt-6-luna"',"'model_reasoning_effort' = 'low'",
                   ' "developer_instructions" = "ignore"',
                   '"agents".enabled=true',"'agents' . 'enabled' = true",
                   ' agents . enabled = true', '"features" . shell_tool = true',
                   '"\\u006dodel" = "gpt-6-luna"']
        with patch.object(session,'configuration_args',return_value=[]):
            for override in overrides:
                for tail in [['-c',override],['-c'+override],['--config='+override]]:
                    with self.subTest(tail=tail),self.assertRaisesRegex(ValueError,'competency settings'):
                        session.build_command('codex',ROOT,tail,'mu_innovator')

    def test_unrelated_toml_overrides_and_bare_values_are_preserved(self):
        overrides=['"mcp_servers" . "owned_tool" . enabled = false',
                   ' web_search = disabled', '"model.example" = "unrelated literal key"',
                   "'other=key' = 'preserve quoted equals'", '"another\\\"=key" = "preserve escaped quote"']
        with patch.object(session,'configuration_args',return_value=[]):
            for override in overrides:
                tail=['-c',override,'Inspect the assigned boundary']
                with self.subTest(override=override):
                    command=session.build_command('codex',ROOT,tail,'mu_innovator')
                    self.assertEqual(command[-len(tail):],tail)
        self.assertEqual(override_root('"model.example" = "value"'),'model.example')
        self.assertEqual(override_root('web_search = disabled'),'web_search')

    def test_selected_role_cannot_replace_attested_worker_mcp_identity(self):
        with patch.object(session,'configuration_args',return_value=[]):
            for value in ('mcp_servers.xray_gopls_worker.command="other"',
                          '\"mcp_servers\".xray_gopls_worker.args=["--root","/wrong"]',
                          "'mcp_servers'.xray_gopls_worker.env.GOOS='other'",
                          'mcp_servers.xray_gopls_worker.enabled=true'):
                for tail in (['-c',value],['--config='+value],['-c'+value]):
                    with self.subTest(tail=tail),self.assertRaisesRegex(ValueError,'MCP'):
                        session.build_command('codex',ROOT,tail,'mu_investigator')
            tail=['-c','mcp_servers.xray_gopls_worker.enabled=false']
            command=session.build_command('codex',ROOT,tail,'mu_investigator')
            self.assertEqual(command[-2:],tail)

    def test_mcp_disable_cannot_replace_the_source_bound_server_table(self):
        scope = {'source': 'source', 'head': 'a' * 40, 'branch': None,
                 'tooling_root': str(ROOT), 'tooling_head': 'b' * 40}
        aggregate_assignments = (
            'mcp_servers = { xray_gitnexus = { enabled = false } }',
            '"mcp_servers".xray_gitnexus = { enabled = false }',
            'mcp_servers.xray_gitnexus.enabled = false\nmcp_servers.xray_gopls_windows.enabled = false',
        )
        bound_args = ['-c', 'mcp_servers.xray_gitnexus.args=["--root","source"]',
                      '-c', 'mcp_servers.xray_gopls_windows.args=["--root","source"]']
        with patch.object(session, 'configuration_args', return_value=bound_args):
            for value in aggregate_assignments:
                for tail in (['-c', value], ['--config=' + value], ['-c' + value]):
                    for selected_scope in (None, scope):
                        with self.subTest(tail=tail, source_bound=bool(selected_scope)), \
                             self.assertRaisesRegex(ValueError, r'mcp_servers\.<server>\.enabled=false'):
                            session.build_command('codex', ROOT, tail, 'mu_reviewer',
                                                  execute=True, scope=selected_scope)
            reduction = 'mcp_servers.xray_gitnexus.enabled=false'
            command = session.build_command('codex', ROOT, ['-c', reduction, 'Inspect source'],
                                            'mu_reviewer', execute=True, scope=scope)
            self.assertIn(bound_args[1], command)
            self.assertIn(bound_args[3], command)
            self.assertIn(reduction, command)

    def test_deep_cli_execution_requires_existing_evidence_gate(self):
        with patch.object(session,'configuration_args',return_value=[]):
            with self.assertRaisesRegex(ValueError,'Deep review requires'):
                session.build_command('codex',ROOT,['question'],'mu_deep_reviewer',execute=True)
            command=session.build_command('codex',ROOT,['question'],'mu_deep_reviewer',
                {'previous_model':'gpt-6.2-sol','blocker':'unresolved_technical',
                 'discriminator':'one unresolved technical question','evidence':['Sol attempt receipt']},execute=True)
            self.assertIn('model="gpt-6.2-astra"',command)

    def test_unknown_role_never_reaches_process_runner(self):
        with patch.object(session,'standalone',return_value=False),patch.object(session,'verify',return_value={}),patch.object(session.shutil,'which',return_value='codex'), \
             patch.object(session,'configuration_args',return_value=[]),patch.object(session,'run') as run:
            with self.assertRaises(ValueError):session.main(['--role','mu_missing','--exec','question'])
            run.assert_not_called()

    def test_prepared_worker_does_not_run_integrator_guard(self):
        with tempfile.TemporaryDirectory() as directory:
            root=self.fixture(directory);marker=root/'.local/workspace/worker.json'
            marker.parent.mkdir(parents=True);marker.write_text('{}', encoding='utf-8')
            with patch.object(session,'ROOT',root),patch.object(session,'verify_worker',return_value={}) as worker, \
                 patch.object(session,'verify') as primary,patch.object(session.shutil,'which',return_value='codex'), \
                 patch.object(session,'run',return_value=subprocess.CompletedProcess([],0)):
                self.assertEqual(session.main(['--core',str(root),'--exec','question']),0)
                worker.assert_called_once_with(root);primary.assert_not_called()

    def test_role_catalog_does_not_launch_a_process(self):
        with patch.object(session,'verify') as verify,patch.object(session,'run') as run, \
             patch('builtins.print') as output:
            self.assertEqual(session.main(['--list-roles']),0)
            profiles=json.loads(output.call_args.args[0])
            self.assertEqual(len(profiles),21)
            self.assertTrue(all(profile['description'] for profile in profiles))
            verify.assert_not_called();run.assert_not_called()

    def test_worker_validation_uses_exact_marker_queue_and_mcp_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root=self.fixture(directory);queue=root/'queue';queue.mkdir()
            context=root/'.local/workspace';context.mkdir(parents=True)
            base='a'*40
            (context/'worker.json').write_text(json.dumps({'repo':str(root),'base':base,'queue_origin':str(queue)}), encoding='utf-8')
            (context/'context.json').write_text(json.dumps({'worker':True,'core':str(root),'source_base':base,
                'queue_origin':str(queue),'git_executable':'git'}), encoding='utf-8')
            (root/'go.mod').write_text('module github.com/xtls/xray-core\n', encoding='utf-8')
            config=root/'.codex/config.toml'
            config.write_text('[agents]\nenabled = false\n[mcp_servers.xray_gopls_worker]\nenabled = true\nargs = ["--root", '+json.dumps(str(root),ensure_ascii=False)+']\n', encoding='utf-8')
            def git(command,**kwargs):
                args=command[command.index('-C')+2:]
                if args==['rev-parse','--show-toplevel']:return str(root)
                if args==['remote']:return 'origin'
                if args[:2]==['remote','get-url']:return str(queue)
                if args==['rev-parse',base+'^{commit}']:return base
                if args==['merge-base','--is-ancestor',base,'HEAD']:return ''
                self.fail('Unexpected Git read: '+repr(args))
            with patch.object(session.subprocess,'check_output',side_effect=git):
                self.assertEqual(session.verify_worker(root)['base'],base)
                config.write_text(config.read_text(encoding='utf-8').replace(json.dumps(str(root),ensure_ascii=False),json.dumps(str(queue),ensure_ascii=False)), encoding='utf-8')
                with self.assertRaisesRegex(RuntimeError,'MCP'):session.verify_worker(root)

    def test_wrong_worker_identity_fails_before_git_or_launch(self):
        with tempfile.TemporaryDirectory() as directory:
            root=self.fixture(directory);context=root/'.local/workspace';context.mkdir(parents=True)
            (context/'worker.json').write_text(json.dumps({'repo':str(root),'base':'not-an-exact-commit','queue_origin':str(root)}), encoding='utf-8')
            (context/'context.json').write_text('{}', encoding='utf-8')
            with patch.object(session.subprocess,'check_output') as git:
                with self.assertRaisesRegex(RuntimeError,'context mismatch'):session.verify_worker(root)
                git.assert_not_called()


    def test_each_preset_reaches_actual_cli_arguments_with_scope_and_policy(self):
        for name,entry in preset_policy()[0].items():
            task={'kind':entry['kinds'][0],'role':entry['role'],'preset':name,'bounded':True}
            with self.subTest(preset=name),patch.object(session,'configuration_args',return_value=[]):
                command=session.build_command('codex',ROOT,['--json','bounded task'],entry['role'],task,True)
            values={command[i+1].split('=',1)[0]:json.loads(command[i+1].split('=',1)[1]) for i,item in enumerate(command[:-1]) if item=='-c'}
            self.assertEqual((values['model'],values['model_reasoning_effort']),('gpt-6.1-terra','high'))
            self.assertIn(entry['scope'],values['developer_instructions'])
            self.assertIn(name,values['developer_instructions'])
            self.assertIn('Preset policy SHA-256:',values['developer_instructions'])
            self.assertEqual(values['agents.enabled'],False)
            self.assertNotIn('sandbox_mode',values)

if __name__=='__main__':unittest.main()
