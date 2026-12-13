#!/usr/bin/env python3
"""Exercise the shipped hook commands using pinned native event shapes."""

import copy
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import threading
import time

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parent / 'plugins/codex-advisor'
FIXTURE = json.loads((HERE / 'fixtures/hooks.json').read_text())
MANIFEST = json.loads((PLUGIN / 'hooks/hooks.json').read_text())
REFERENCES = PLUGIN / 'skills/orchestration/references'
CANONICAL = (REFERENCES / 'consult-posture.md').read_text()
PROFILE = (REFERENCES / 'routing-profile.md').read_text()
assert set(MANIFEST['hooks']) == {'SessionStart', 'PreToolUse', 'PostToolUse'}
for hook in (hook for groups in MANIFEST['hooks'].values() for group in groups for hook in group['hooks']):
    # Windows runs hook commands in PowerShell, which reads the plugin root as $env:PLUGIN_ROOT.
    assert hook.get('commandWindows') == hook['command'].replace('$PLUGIN_ROOT', '$env:PLUGIN_ROOT'), hook


def run(event, disabled=False, plugin=PLUGIN):
    groups = MANIFEST['hooks'][event['hook_event_name']]
    commands = [hook['command'] for group in groups for hook in group['hooks']
                if re.search(group.get('matcher', ''), event.get('tool_name', event.get('source', '')))]
    assert len(commands) == 1
    result = subprocess.run(['sh', '-c', ':' if disabled else commands[0]],
                            input=json.dumps(event), text=True, encoding='utf-8', capture_output=True,
                            env={**os.environ, 'PLUGIN_ROOT': str(plugin)}, timeout=12)
    assert result.returncode == 0 and not result.stderr, (result.returncode, result.stderr)
    if not result.stdout:
        return None
    output = json.loads(result.stdout)['hookSpecificOutput']
    assert output['hookEventName'] == event['hook_event_name']
    return output['additionalContext']


def pending(event, *expected, plugin=PLUGIN):
    def require_pending(value):
        assert value and 'affected work remains pending' in value, value
        for text in expected:
            assert text in value, (text, value)
    require_pending(run(event, plugin=plugin))
    try:
        require_pending(run(event, disabled=True, plugin=plugin))
    except AssertionError:
        pass
    else:
        raise AssertionError('Surfacing assertion accepted a disabled hook')


def confirmed(event, model, effort):
    line = (f"Codex Advisor: {event['tool_input']['agent_type']} identity, model, and effort match the host "
            f"record at {model}[{effort}]; working directory and permissions were not checked.")
    def require_confirmed(value):
        assert value == line, value
    require_confirmed(run(event))
    try:
        require_confirmed(run(event, disabled=True))
    except AssertionError:
        pass
    else:
        raise AssertionError('Confirmation assertion accepted a disabled hook')


def block(name):
    return re.search(r'<!-- consult-posture:' + name + r':start -->.*?<!-- consult-posture:' +
                     name + r':end -->', CANONICAL, re.S)[0]


def write(path, rows):
    path.write_text(''.join(json.dumps(row) + '\n' for row in rows))


def check_launcher(root):
    if os.name == 'nt':
        return
    commands = root / 'interpreters'
    commands.mkdir()
    probe = commands / 'python3'
    probe.write_text('#!/bin/sh\nexit 1\n')
    probe.chmod(0o700)
    fallback = commands / 'python'
    fallback.write_text('#!/bin/sh\nexec ' + shlex.quote(sys.executable) + ' "$@"\n')
    fallback.chmod(0o700)
    command = ['/bin/sh', str(PLUGIN / 'scripts/run-python.sh'), '-c',
               'import json,sys; print(json.dumps([sys.argv[1],sys.stdin.read(),sys.dont_write_bytecode,sys.stdout.encoding]))',
               'spaces and 中文']
    result = subprocess.run(command, input='request body', text=True, encoding='utf-8',
                            capture_output=True, env={**os.environ, 'PATH': str(commands)}, timeout=5)
    assert result.returncode == 0 and not result.stderr, result.stderr
    assert json.loads(result.stdout) == ['spaces and 中文', 'request body', True, 'utf-8']
    fallback.unlink()
    result = subprocess.run(command, text=True, capture_output=True,
                            env={**os.environ, 'PATH': str(commands)}, timeout=5)
    assert result.returncode == 127 and not result.stdout and 'Python 3.11' in result.stderr
    probe.unlink()
    commands.rmdir()
    print('PASS: launcher skips unusable interpreter, preserves arguments/stdin, disables bytecode, fails without Python')


with tempfile.TemporaryDirectory(prefix='codex-advisor-hooks-test-') as directory:
    root = Path(directory)
    check_launcher(root)
    sessions = root / 'sessions/2026/09/26'
    sessions.mkdir(parents=True)
    parent = sessions / 'rollout-parent.jsonl'
    child = sessions / 'rollout-child.jsonl'
    write(parent, [FIXTURE['parent']])
    session = {**FIXTURE['session'], 'transcript_path': str(parent)}
    dispatch = {**FIXTURE['dispatch'], 'transcript_path': str(parent)}
    posture = block('reduced') + '\n\n' + block('adoption')
    assert 'consult-posture:full' not in CANONICAL
    for interactive in ('cli', 'vscode'):
        write(parent, [{**FIXTURE['parent'], 'payload': {**FIXTURE['parent']['payload'], 'source': interactive}}])
        for model in ('gpt-6.3-astra', 'gpt-6-luna', 'gpt-5.6-terra'):
            for source in ('startup', 'resume', 'compact', 'clear'):
                assert run({**session, 'model': model, 'source': source}) == posture
        assert run({key: value for key, value in session.items() if key != 'model'}) == posture
        assert run({**session, 'agent_id': 'child'}) is None
    interactive_parent = [{**FIXTURE['parent'], 'payload': {**FIXTURE['parent']['payload'], 'source': 'cli'}}]
    write(parent, [FIXTURE['parent']])
    assert FIXTURE['parent']['payload']['source'] == 'exec'
    for source in ('startup', 'resume'):
        assert run({**session, 'source': source}) is None
    write(parent, [FIXTURE['child'][0]])
    assert run({**session, 'session_id': FIXTURE['child'][0]['payload']['session_id']}) is None
    write(parent, interactive_parent)
    pending({**session, 'session_id': 'wrong'})
    pending({**session, 'transcript_path': str(sessions / 'absent.jsonl')})
    copy_plugin = root / 'plugin'
    (copy_plugin / 'scripts').mkdir(parents=True)
    copy_refs = copy_plugin / 'skills/orchestration/references'
    copy_refs.mkdir(parents=True)
    for script in ('advisor-hooks.py', 'consult_context.py', 'run-python.sh'):
        (copy_plugin / 'scripts' / script).write_bytes((PLUGIN / 'scripts' / script).read_bytes())
    # Posture selection reads no routing profile: the copy has none and still injects the posture.
    (copy_refs / 'consult-posture.md').write_text(CANONICAL)
    assert run(session, plugin=copy_plugin) == posture
    (copy_refs / 'consult-posture.md').write_text('missing canonical blocks')
    pending(session, plugin=copy_plugin)
    write(parent, [FIXTURE['parent']])
    print('PASS: interactive primary gets the reduced and adoption blocks at any model; exec lane, '
          'delegate, and child header get none; no routing profile read; missing canonical blocks')

    explorer = re.search(r'`ca_explorer`\s+([^\s\[]+)\[([^\]]+)\]', PROFILE)
    explorer_model = explorer[1]
    for effort in [item.strip().rstrip('*') for item in explorer[2].split(',')]:
        event = copy.deepcopy(dispatch)
        event['tool_input']['reasoning_effort'] = effort
        rows = copy.deepcopy(FIXTURE['child'])
        rows[1]['payload'] = {'model': explorer_model, 'effort': effort}
        write(child, rows)
        confirmed(event, explorer_model, effort)
        for key, value in (('model', 'gpt-6.3-astra'), ('effort', 'high')):
            bad = copy.deepcopy(rows)
            bad[1]['payload'][key] = value
            write(child, bad)
            observed = {**rows[1]['payload'], key: value}
            pending(event, f'expected {explorer_model}[{effort}]', f"observed {observed['model']}[{observed['effort']}]")
        write(child, rows)
        missing = copy.deepcopy(event)
        del missing['tool_input']['reasoning_effort']
        pending(missing, 'without reasoning_effort')
    print('PASS: ca_explorer confirmation at each profile effort; wrong model/effort and omitted effort pending '
          'with expected and observed values; disabled negatives')

    review = copy.deepcopy(dispatch)
    review['tool_input'] = {'agent_type': 'ca_advisor', 'task_name': 'review', 'fork_turns': 'none'}
    review['tool_response'] = '{"task_name":"/root/review"}'
    advisor_rows = copy.deepcopy(FIXTURE['child'])
    advisor_rows[0]['payload']['agent_role'] = 'ca_advisor'
    advisor_rows[0]['payload']['source']['subagent']['thread_spawn'].update(agent_role='ca_advisor',
                                                                            agent_path='/root/review')

    def primary(event, model='gpt-6.3-astra', effort='high'):
        write(parent, [FIXTURE['parent'],
                       {'type': 'turn_context', 'payload': {'turn_id': event['turn_id'], 'model': model, 'effort': effort}},
                       {'type': 'response_item', 'payload': {
                           'type': 'function_call', 'namespace': 'collaboration', 'name': 'spawn_agent',
                           'call_id': event['tool_use_id'], 'arguments': json.dumps(event['tool_input'])}}])

    def advisor_child(model, effort):
        rows = copy.deepcopy(advisor_rows)
        rows[1]['payload'] = {'model': model, 'effort': effort}
        write(child, rows)

    for primary_effort, child_effort, raised in (('high', 'high', None), ('high', 'xhigh', 'xhigh'),
                                                 ('ultra', 'ultra', None), ('ultra', 'xhigh', None)):
        event = copy.deepcopy(review)
        if raised:
            event['tool_input']['reasoning_effort'] = raised
        primary(event, effort=primary_effort)
        advisor_child('gpt-6.3-astra', child_effort)
        confirmed(event, 'gpt-6.3-astra', child_effort)
    for primary_effort, model, effort in (('high', 'gpt-6-luna', 'high'), ('high', 'gpt-6.3-astra', 'medium'),
                                          ('ultra', 'gpt-6.3-astra', 'high')):
        primary(review, effort=primary_effort)
        advisor_child(model, effort)
        pending(review, f'expected the primary model gpt-6.3-astra at effort {primary_effort} or higher',
                f'observed {model}[{effort}]')
    advisor_child('gpt-6.3-astra', 'high')
    write(parent, [FIXTURE['parent']])
    pending(review, 'exactly once')
    primary(review)
    pending({**review, 'turn_id': 'other-turn'}, 'current turn')
    write(parent, [FIXTURE['parent']])
    write(child, FIXTURE['child'])
    print('PASS: ca_advisor confirmed at the primary model with equal, raised, or host-mode effort; other model, '
          'lower effort, and missing primary record pending; disabled negatives')

    write(child, FIXTURE['child'])
    fixture_turn = FIXTURE['child'][1]['payload']
    confirmed(dispatch, fixture_turn['model'], fixture_turn['effort'])
    for mutation in ('missing-turn', 'missing-effort', 'conflicting-turn', 'wrong-parent',
                     'wrong-path', 'wrong-role', 'wrong-session', 'source-parent', 'source-role',
                     'duplicate-header'):
        rows = copy.deepcopy(FIXTURE['child'])
        if mutation == 'missing-turn':
            rows.pop()
        elif mutation == 'missing-effort':
            del rows[1]['payload']['effort']
        elif mutation == 'conflicting-turn':
            rows.append({'type': 'turn_context', 'payload': {'model': 'wrong', 'effort': 'high'}})
        elif mutation == 'wrong-parent':
            rows[0]['payload']['parent_thread_id'] = 'unrelated'
        elif mutation == 'wrong-path':
            rows[0]['payload']['source']['subagent']['thread_spawn']['agent_path'] = '/other/task'
        elif mutation == 'wrong-role':
            rows[0]['payload']['agent_role'] = 'ca_advisor'
        elif mutation == 'wrong-session':
            rows[0]['payload']['session_id'] = 'unrelated'
        elif mutation == 'source-parent':
            rows[0]['payload']['source']['subagent']['thread_spawn']['parent_thread_id'] = 'unrelated'
        elif mutation == 'source-role':
            rows[0]['payload']['source']['subagent']['thread_spawn']['agent_role'] = 'unrelated'
        else:
            rows.append(rows[0])
        write(child, rows)
        pending(dispatch)
    write(child, FIXTURE['child'])
    duplicate = sessions / 'rollout-duplicate.jsonl'
    write(duplicate, FIXTURE['child'])
    pending(dispatch)
    duplicate.unlink()
    for response in ('not json', '{}', '{"task_name":"/root/other"}'):
        pending({**dispatch, 'tool_response': response})
    pending({**dispatch, 'tool_input': None})
    pending({**dispatch, 'tool_input': {'agent_type': 'ca_unknown'}})
    pending({**dispatch, 'session_id': 'wrong'})
    child.unlink()
    pending(dispatch)
    writer = threading.Thread(target=lambda: (time.sleep(0.3), write(child, FIXTURE['child'])))
    writer.start()
    confirmed(dispatch, fixture_turn['model'], fixture_turn['effort'])
    writer.join()
    assert run({**dispatch, 'tool_input': {'agent_type': 'default'}}) is None
    assert sorted(p.name for p in sessions.iterdir()) == ['rollout-child.jsonl', 'rollout-parent.jsonl']
    assert sorted(p.name for p in root.iterdir()) == ['plugin', 'sessions']
    assert not list(copy_plugin.rglob('__pycache__'))
    print('PASS: native response/path/header join, bounded race, missing/ambiguous/conflicting evidence; disabled negatives')

print('PASS: hooks are stateless; no primary Stop or SubagentStop enforcement in this scoped group')
