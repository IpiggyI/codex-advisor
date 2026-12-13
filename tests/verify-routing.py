#!/usr/bin/env python3
"""Check that invalid native routing is rejected before dispatch, through the shipped hook command."""

import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

PLUGIN = Path(__file__).resolve().parents[1] / 'plugins/codex-advisor'
FIXTURE = json.loads((Path(__file__).parent / 'fixtures/hooks.json').read_text())
SPAWN = 'collaborationspawn_agent'
CONTINUE = ('collaborationfollowup_task', 'collaborationsend_message')
TURN = '44444444-4444-4444-4444-444444444444'
PRIMARY = ('gpt-6.3-astra', 'high')


class RoutingGate(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ca-routing-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'sessions/2026/10/05'
        self.root.mkdir(parents=True)
        self.parent = self.root / 'parent.jsonl'
        self.child = self.root / 'child.jsonl'
        self.rows = copy.deepcopy(FIXTURE['child'])
        self.write(self.parent, [FIXTURE['parent']])
        self.write(self.child, self.rows)

    def write(self, path, rows):
        path.write_text(''.join(json.dumps(row) + '\n' for row in rows))

    def turn(self, model=PRIMARY[0], effort=PRIMARY[1]):
        return {'type': 'turn_context', 'payload': {'turn_id': TURN, 'model': model, 'effort': effort}}

    def function_call(self, arguments, tool=SPAWN, call_id='call_route'):
        return {'type': 'response_item', 'payload': {
            'type': 'function_call', 'namespace': 'collaboration', 'name': tool.removeprefix('collaboration'),
            'call_id': call_id, 'arguments': json.dumps(arguments)}}

    def call(self, arguments, tool=SPAWN, mutate=None, rows=None, call_id='call_route'):
        event = {'hook_event_name': 'PreToolUse', 'tool_name': tool,
                 'session_id': FIXTURE['parent']['payload']['session_id'],
                 'turn_id': TURN, 'tool_use_id': call_id,
                 'transcript_path': str(self.parent), 'tool_input': arguments}
        if rows is None:
            rows = [copy.deepcopy(FIXTURE['parent']), self.turn(), self.function_call(arguments, tool)]
        if mutate:
            mutate(event, rows)
        self.write(self.parent, rows)
        manifest = json.loads((PLUGIN / 'hooks/hooks.json').read_text())
        groups = manifest['hooks'].get('PreToolUse', [])
        commands = [h['command'] for g in groups if re.search(g.get('matcher', ''), tool) for h in g['hooks']]
        self.assertEqual(len(commands), 1, 'Shipped PreToolUse wiring is missing or ambiguous')
        result = subprocess.run(['sh', '-c', commands[0]], input=json.dumps(event), text=True,
                                env=dict(os.environ, PLUGIN_ROOT=str(PLUGIN)), capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(result.stderr)
        return json.loads(result.stdout)['hookSpecificOutput'] if result.stdout else {}

    def denied(self, arguments, *expected, tool=SPAWN, mutate=None, rows=None, call_id='call_route'):
        result = self.call(arguments, tool, mutate, rows, call_id)
        self.assertEqual(result.get('permissionDecision'), 'deny', result)
        reason = result.get('permissionDecisionReason', '')
        self.assertTrue(reason.startswith('Codex Advisor route check:'), reason)
        for value in expected:
            self.assertIn(value, reason)
        return reason

    def allowed(self, arguments, tool=SPAWN, mutate=None, rows=None, call_id='call_route'):
        self.assertEqual(self.call(arguments, tool, mutate, rows, call_id), {})

    def explorer(self, effort='xhigh', **extra):
        args = {'agent_type': 'ca_explorer', 'fork_turns': 'none', 'task_name': 'trace',
                'message': 'gAAAA-native-opaque-task-packet', 'reasoning_effort': effort}
        return {**args, **extra}

    def advisor(self, **extra):
        return {'agent_type': 'ca_advisor', 'fork_turns': 'none', 'task_name': 'review',
                'message': 'gAAAA-native-opaque-review-packet', **extra}

    def continuation(self, target='fixture_explorer'):
        return {'target': target, 'message': 'gAAAA-native-opaque-correction'}

    def test_shipped_entries_pass(self):
        for effort in ('xhigh', 'max'):
            self.allowed(self.explorer(effort))
        self.allowed(self.explorer(model='gpt-6-luna'))
        self.allowed(self.advisor())
        self.allowed(self.advisor(model=PRIMARY[0]))
        for effort in ('high', 'xhigh', 'max'):
            self.allowed(self.advisor(reasoning_effort=effort))

    def test_former_or_unknown_entry_lists_shipped_entries(self):
        for entry in ('ca_worker_crux_m', 'ca_explorer_mainstay_m', 'ca_advisor_rescue_h', 'ca_unknown'):
            with self.subTest(entry=entry):
                self.denied({**self.explorer(), 'agent_type': entry}, entry, 'ca_advisor, ca_explorer')

    def test_fork_turns_must_be_none(self):
        for value in ('all', None):
            for args in (self.explorer(fork_turns=value), self.advisor(fork_turns=value)):
                with self.subTest(entry=args['agent_type'], fork_turns=value):
                    self.denied(args, 'fork_turns: none')

    def test_task_name_and_message_must_be_nonempty(self):
        for field, value in (('task_name', ''), ('task_name', ' '), ('task_name', None),
                             ('message', ''), ('message', None)):
            with self.subTest(field=field, value=value):
                self.denied(self.explorer(**{field: value}), field, 'nonempty')

    def test_explorer_effort_and_model_stay_inside_the_entry(self):
        for effort in ('high', 'low', 'ultra', None):
            with self.subTest(effort=effort):
                self.denied(self.explorer(effort), 'reasoning_effort xhigh or max')
        self.denied(self.explorer(model='gpt-6.3-astra'), 'gpt-6-luna', 'omit model')

    def test_advisor_model_must_equal_the_primary(self):
        self.denied(self.advisor(model='gpt-6-luna'), 'primary model ' + PRIMARY[0], 'omit model')

    def test_advisor_effort_cannot_fall_below_the_primary(self):
        for effort in ('low', 'medium'):
            with self.subTest(effort=effort):
                self.denied(self.advisor(reasoning_effort=effort), 'primary effort high',
                            'omit reasoning_effort or pass one of: high, xhigh, max')
        self.denied(self.advisor(reasoning_effort='extreme'), 'low < medium < high < xhigh < max')

    def test_primary_host_effort_compares_at_its_underlying_effort(self):
        rows = lambda args: [copy.deepcopy(FIXTURE['parent']), self.turn(effort='ultra'), self.function_call(args)]
        for effort in ('xhigh', 'ultra', 'max'):
            args = self.advisor(reasoning_effort=effort)
            self.allowed(args, rows=rows(args))
        args = self.advisor(reasoning_effort='high')
        self.denied(args, 'primary effort ultra', 'pass one of: xhigh, max', rows=rows(args))

    def test_parallel_spawns_in_one_turn_both_pass(self):
        explorer, advisor = self.explorer(), self.advisor(reasoning_effort='high')
        rows = [copy.deepcopy(FIXTURE['parent']), self.turn(),
                self.function_call(explorer, call_id='call_explorer'),
                self.function_call(advisor, call_id='call_advisor')]
        self.allowed(explorer, rows=copy.deepcopy(rows), call_id='call_explorer')
        self.allowed(advisor, rows=copy.deepcopy(rows), call_id='call_advisor')
        lowered = self.advisor(reasoning_effort='low')
        rows[-1] = self.function_call(lowered, call_id='call_advisor')
        self.denied(lowered, 'primary effort high', rows=rows, call_id='call_advisor')

    def test_primary_dial_is_bound_to_call_turn_and_parent(self):
        mutations = {
            'call id': lambda e, r: e.update(tool_use_id='other'),
            'missing call id': lambda e, r: e.pop('tool_use_id'),
            'duplicate call': lambda e, r: r.append(copy.deepcopy(r[-1])),
            'call arguments': lambda e, r: r[-1]['payload'].update(arguments='{}'),
            'call tool': lambda e, r: r[-1]['payload'].update(name='list_agents'),
            'call namespace': lambda e, r: r[-1]['payload'].update(namespace='other'),
            'turn': lambda e, r: e.update(turn_id='other'),
            'missing turn': lambda e, r: e.pop('turn_id'),
            'parent': lambda e, r: e.update(session_id='other'),
            'missing primary effort': lambda e, r: r[1]['payload'].pop('effort'),
            'missing primary model': lambda e, r: r[1]['payload'].pop('model'),
            'completed call': lambda e, r: r.append({'type': 'response_item', 'payload': {
                'type': 'function_call_output', 'call_id': e['tool_use_id'], 'output': 'done'}}),
            'turn after call': lambda e, r: r.append(self.turn()),
            'compaction after call': lambda e, r: r.append({'type': 'compacted', 'payload': {}}),
            'task boundary before call': lambda e, r: r.insert(2, {
                'type': 'event_msg', 'payload': {'type': 'task_complete', 'turn_id': TURN}}),
        }
        for label, mutate in mutations.items():
            with self.subTest(invalid=label):
                self.denied(self.advisor(reasoning_effort='xhigh'), mutate=mutate)

    def test_advisor_without_explicit_dial_reads_no_transcript(self):
        # The host passes the primary's dial to an entry that pins none; only explicit values need the record.
        self.allowed(self.advisor(), rows=[copy.deepcopy(FIXTURE['parent'])])

    def test_continuation_to_native_entries_is_denied(self):
        for entry in ('ca_explorer', 'ca_advisor', 'ca_worker_crux_m'):
            self.rows[0]['payload']['agent_role'] = entry
            self.rows[0]['payload']['source']['subagent']['thread_spawn']['agent_role'] = entry
            self.write(self.child, self.rows)
            for tool in CONTINUE:
                for target in ('fixture_explorer', '/root/fixture_explorer', self.rows[0]['payload']['id']):
                    with self.subTest(entry=entry, tool=tool, target=target):
                        self.denied(self.continuation(target), entry, 'spawn a fresh', 'task_name',
                                    tool=tool, rows=[copy.deepcopy(FIXTURE['parent'])])

    def test_continuation_target_must_resolve(self):
        for tool in CONTINUE:
            for target in ('absent', '', None):
                self.denied(self.continuation(target), tool=tool, rows=[copy.deepcopy(FIXTURE['parent'])])
        self.write(self.root / 'duplicate.jsonl', self.rows)
        self.denied(self.continuation(), tool=CONTINUE[0], rows=[copy.deepcopy(FIXTURE['parent'])])

    def test_missing_or_conflicting_target_identity_is_denied(self):
        for entry in (None, ''):
            self.rows[0]['payload']['agent_role'] = entry
            self.write(self.child, self.rows)
            for tool in CONTINUE:
                self.denied(self.continuation(), tool=tool, rows=[copy.deepcopy(FIXTURE['parent'])])
        self.rows[0]['payload']['agent_role'] = 'default'
        self.write(self.child, self.rows)
        self.denied(self.continuation(), tool=CONTINUE[0], rows=[copy.deepcopy(FIXTURE['parent'])])

    def test_unrelated_entries_and_threads_pass(self):
        self.allowed({'agent_type': 'default'})
        self.allowed({'agent_type': 'explorer', 'fork_turns': 'all'})
        self.allowed(self.continuation('/root'), tool='collaborationsend_message',
                     rows=[copy.deepcopy(FIXTURE['parent'])])
        self.rows[0]['payload']['agent_role'] = 'default'
        self.rows[0]['payload']['source']['subagent']['thread_spawn']['agent_role'] = 'default'
        self.write(self.child, self.rows)
        for tool in CONTINUE:
            self.allowed(self.continuation(), tool=tool, rows=[copy.deepcopy(FIXTURE['parent'])])


if __name__ == '__main__':
    unittest.main(verbosity=2)
