#!/usr/bin/env python3
"""Verify native route admission, dispatch confirmation, and opaque packet delivery using a loopback provider."""

import argparse
import hashlib
import http.server
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading

REPO = Path(__file__).resolve().parents[1]
PLUGIN = REPO / 'plugins/codex-advisor'


PRIMARY = ('gpt-6.2-sol', 'medium')


def spawn(name, entry, expect=(), **extra):
    arguments = {'agent_type': entry, 'fork_turns': 'none', 'task_name': name,
                 'message': 'gAAAA-native-fixture-' + name, **extra}
    return {'id': name, 'tool': 'spawn_agent', 'arguments': arguments, 'expect': expect}


def follow(name, tool, target, expect):
    return {'id': name, 'tool': tool, 'arguments': {'target': target, 'message': 'gAAAA-native-fixture-' + name},
            'expect': expect}


def steps():
    """Each step is one model response; a step with two calls is a parallel spawn in one turn."""
    return [
        [spawn('former_entry', 'ca_worker_crux_m', ('ca_advisor, ca_explorer',), reasoning_effort='xhigh')],
        [spawn('explorer_effort', 'ca_explorer', ('xhigh or max',), reasoning_effort='high')],
        [spawn('advisor_lower', 'ca_advisor', ('primary effort medium', 'medium, high, xhigh, max'),
               reasoning_effort='low')],
        [spawn('advisor_model', 'ca_advisor', ('primary model gpt-6.2-sol',), model='gpt-6-luna')],
        [spawn('explorer', 'ca_explorer', reasoning_effort='xhigh')],
        [spawn('advisor', 'ca_advisor')],
        [follow('followup_explorer', 'followup_task', 'explorer', ('spawn a fresh ca_explorer',))],
        [follow('message_advisor', 'send_message', 'advisor', ('spawn a fresh ca_advisor',))],
        [spawn('parallel_explorer', 'ca_explorer', reasoning_effort='max'),
         spawn('parallel_advisor', 'ca_advisor', reasoning_effort='high')],
    ]


EXPECTED_DIALS = {'/root/explorer': ('ca_explorer', 'gpt-6-luna', 'xhigh'),
                  '/root/advisor': ('ca_advisor', *PRIMARY),
                  '/root/parallel_explorer': ('ca_explorer', 'gpt-6-luna', 'max'),
                  '/root/parallel_advisor': ('ca_advisor', 'gpt-6.2-sol', 'high')}


def from_parent(request):
    # A child opened with fork_turns none never sees the parent's prompt.
    return 'LOCAL_PARENT' in json.dumps(request.get('input', []))


def message(text, identity):
    return {'type': 'message', 'id': identity, 'role': 'assistant', 'channel': 'commentary',
            'status': 'completed', 'content': [{'type': 'output_text', 'text': text}]}


def response_items(request, plan):
    if not from_parent(request):
        return [message('LOCAL_COMPLETE', 'msg_complete')]
    done = sum(item.get('type') == 'function_call_output' for item in request.get('input', []))
    seen = 0
    for step in plan:
        if done < seen + len(step):
            return [{'type': 'function_call', 'id': 'fc_' + case['id'], 'call_id': case['id'],
                     'namespace': 'collaboration', 'name': case['tool'],
                     'arguments': json.dumps(case['arguments']), 'status': 'completed'} for case in step]
        seen += len(step)
    return [message('LOCAL_COMPLETE', 'msg_complete')]


def response_events(items):
    events = [{'type': 'response.created', 'response': {'id': 'resp_local', 'status': 'in_progress', 'output': []}}]
    for index, item in enumerate(items):
        call = item['type'] == 'function_call'
        events.append({'type': 'response.output_item.added', 'output_index': index,
                       'item': dict(item, status='in_progress', **({'arguments': ''} if call else {'content': []}))})
        delta = {'type': 'response.function_call_arguments.delta' if call else 'response.output_text.delta',
                 'item_id': item['id'], 'output_index': index,
                 'delta': item['arguments'] if call else item['content'][0]['text']}
        if not call:
            delta['content_index'] = 0
        events.extend([delta, {'type': 'response.output_item.done', 'output_index': index, 'item': item}])
    events.append({'type': 'response.completed', 'response': {'id': 'resp_local', 'status': 'completed',
                   'output': items, 'usage': {'input_tokens': 100, 'output_tokens': 10, 'total_tokens': 110}}})
    return events


class Endpoint(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.requests.append(request)
        events = response_events(response_items(request, self.server.plan))
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.end_headers()
        for event in events:
            self.wfile.write(('data: ' + json.dumps(event) + '\n\n').encode())

    def log_message(self, *args):
        pass


def command(arguments, env, cwd):
    return subprocess.run(arguments, env=env, cwd=cwd, text=True, capture_output=True, timeout=90, check=True)


def install(root, home, env, cwd, plugin):
    source = root / 'source'
    (source / '.agents/plugins').mkdir(parents=True)
    shutil.copy2(REPO / '.agents/plugins/marketplace.json', source / '.agents/plugins')
    copied = source / 'plugins/codex-advisor'
    shutil.copytree(plugin, copied)
    (copied / '.mcp.json').unlink()
    command(['codex', 'plugin', 'marketplace', 'add', str(source), '--json'], env, cwd)
    command(['codex', 'plugin', 'add', 'codex-advisor@codex-advisor', '--json'], env, cwd)
    version = json.loads((plugin / '.codex-plugin/plugin.json').read_text())['version']
    cache = home / 'plugins/cache/codex-advisor/codex-advisor' / version
    command(['sh', str(cache / 'scripts/install-agents.sh'), '--target-dir', str(home / 'agents')], env, cwd)
    hashes = {}
    for name in ('scripts/advisor-hooks.py', 'hooks/hooks.json', 'scripts/run-python.sh'):
        assert (cache / name).read_bytes() == (plugin / name).read_bytes(), name
        hashes[name] = hashlib.sha256((cache / name).read_bytes()).hexdigest()
    return hashes


def configure(home, port):
    (home / 'config.toml').write_text(f'model = "{PRIMARY[0]}"\nmodel_reasoning_effort = "{PRIMARY[1]}"\n'
        'approval_policy = "never"\nsandbox_mode = "read-only"\nmodel_provider = "local"\n'
        '[features]\nhooks = true\nmulti_agent_v2 = true\ncode_mode = false\n'
        'code_mode_only = false\ncode_mode_host = false\nplugins = true\n'
        '[agents]\nenabled = true\n'
        '[model_providers.local]\nname = "Local test"\n'
        f'base_url = "http://127.0.0.1:{port}/v1"\n'
        'wire_api = "responses"\nrequires_openai_auth = false\n'
        'request_max_retries = 0\nstream_max_retries = 0\n')


def child_evidence(home):
    children = []
    for path in (home / 'sessions').rglob('*.jsonl'):
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        meta = rows[0]['payload']
        if not meta.get('parent_thread_id'):
            continue
        packets = [part['encrypted_content'] for row in rows if row['type'] == 'response_item'
                   and row['payload'].get('type') == 'agent_message'
                   for part in row['payload'].get('content', []) if part.get('type') == 'encrypted_content']
        turns = [row['payload'] for row in rows if row['type'] == 'turn_context']
        children.append({'task': meta['source']['subagent']['thread_spawn']['agent_path'],
                         'id': meta['id'], 'role': meta['agent_role'],
                         'dials': [{'model': t['model'], 'effort': t['effort']} for t in turns],
                         'packet_sha256': [hashlib.sha256(p.encode()).hexdigest() for p in packets]})
    return children


def verify(endpoint, children):
    parents = [request for request in endpoint.requests if from_parent(request)]
    outputs = {item['call_id']: item['output'] for request in parents
               for item in request.get('input', []) if item.get('type') == 'function_call_output'}
    context = json.dumps(parents)
    expected_packets = {target: [] for target in EXPECTED_DIALS}
    results = []
    for case in (case for step in endpoint.plan for case in step):
        output = outputs[case['id']]
        denied = output.startswith('Tool call blocked by PreToolUse hook: Codex Advisor route check:')
        assert denied == bool(case['expect']), (case['id'], output)
        for value in case['expect']:
            assert value in output, (case['id'], value, output)
        if not denied:
            target = '/root/' + case['arguments']['task_name']
            assert json.loads(output)['task_name'] == target, output
            expected_packets[target].append(hashlib.sha256(case['arguments']['message'].encode()).hexdigest())
            role, model, effort = EXPECTED_DIALS[target]
            line = f'Codex Advisor: {role} identity, model, and effort match the host record at {model}[{effort}]'
            assert line in context, (case['id'], line)
        results.append({'call': case['id'], 'tool': case['tool'], 'allowed': not denied})
    assert {child['task'] for child in children} == set(EXPECTED_DIALS), children
    for child in children:
        role, model, effort = EXPECTED_DIALS[child['task']]
        assert child['role'] == role and child['dials'], child
        assert all(d == {'model': model, 'effort': effort} for d in child['dials']), child
        assert sorted(child['packet_sha256']) == sorted(expected_packets[child['task']]), child
    return results


def run(plugin=PLUGIN):
    with tempfile.TemporaryDirectory(prefix='ca-native-routing-') as directory:
        root = Path(directory)
        home, cwd = root / 'home', root / 'work'
        home.mkdir()
        cwd.mkdir()
        endpoint = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Endpoint)
        endpoint.requests, endpoint.plan = [], steps()
        listener = threading.Thread(target=endpoint.serve_forever, daemon=True)
        listener.start()
        try:
            configure(home, endpoint.server_port)
            env = dict(os.environ, CODEX_HOME=str(home))
            hashes = install(root, home, env, cwd, plugin)
            command(['codex', 'exec', '--skip-git-repo-check', '--json', '-C', str(cwd),
                     '--dangerously-bypass-hook-trust', 'LOCAL_PARENT'], env, cwd)
            children = child_evidence(home)
            results = verify(endpoint, children)
            return {'host': subprocess.check_output(['codex', '--version'], text=True).strip(),
                    'installed_hashes': hashes, 'cases': results, 'children': children, 'verified': True}
        finally:
            endpoint.shutdown()
            endpoint.server_close()
            listener.join()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-hook-trust-bypass', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if not args.allow_hook_trust_bypass:
        parser.error('User authorization is required for the disposable-home hook trust bypass.')
    result = run()
    if args.output:
        args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
