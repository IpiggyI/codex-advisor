#!/usr/bin/env python3
"""Deterministic native executable replacement, used only by the verifier."""

import json
import os
from pathlib import Path
import subprocess
import sys
import time
import tomllib

root = Path(os.environ['CONSULT_FIXTURE_ROOT'])
scenario = os.environ.get('CONSULT_FIXTURE_CASE', 'plan')
if sys.argv[1:] == ['debug', 'models', '--bundled']:
    print(json.dumps({'models': [{'slug': slug, 'shell_type': 'local',
          'tool_mode': 'code_mode_only',
          'apply_patch_tool_type': 'freeform', 'experimental_supported_tools': ['clock'],
          'supports_search_tool': True, 'use_tools_instructions': True,
          'use_responses_lite': False if scenario == 'image-omit-nonlite' or scenario.startswith('nonlite-') else
                                None if scenario == 'image-omit-unknown-mode' else True}
          for slug in ('gpt-6.3-astra', 'gpt-6.2-astra', 'gpt-6.2-sol', 'gpt-6-luna')]}))
    sys.exit(0)
assert sys.argv[1] == 'app-server'
settings = {}
for index in range(2, len(sys.argv), 2):
    assert sys.argv[index] == '-c'
    parsed = tomllib.loads(sys.argv[index + 1])
    def merge(target, source):
        for key, value in source.items():
            if isinstance(value, dict):
                merge(target.setdefault(key, {}), value)
            else:
                target[key] = value
    merge(settings, parsed)
disabled = settings.get('mcp_servers', {})
stage = 'advisor' if disabled else 'inventory'
record = root / (stage + '-calls.jsonl')
names = ['ordinary', 'dots.and "quotes" \\ unicode雪']
catalog = json.loads(Path(settings['model_catalog_json']).read_text())['models'][0]
assert catalog['slug'] == settings['model']
assert 'tool_mode' not in catalog
assert catalog['shell_type'] == 'disabled' and catalog['apply_patch_tool_type'] is None
assert catalog['experimental_supported_tools'] == [] and catalog['supports_search_tool'] is False
assert catalog['use_tools_instructions'] is False
assert catalog['truncation_policy']['mode'] == 'bytes'
assert settings['history']['persistence'] == 'none'
assert settings['features']['skip_host_skill_discovery'] is True
assert all(v is False for k, v in settings['features'].items() if k != 'skip_host_skill_discovery')
assert settings['features']['memories'] is False
assert settings['memories'] == {'generate_memories': False, 'use_memories': False}
assert Path(settings['log_dir']).parent == Path.cwd()
assert Path(settings['sqlite_home']).parent == Path.cwd()
if stage == 'advisor':
    assert set(disabled) == set(names) and all(v['enabled'] is False for v in disabled.values())
thread = 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'
turn = 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb'


def emit(message):
    print(json.dumps(message), flush=True)


for line in sys.stdin:
    message = json.loads(line)
    method, params = message['method'], message.get('params', {})
    with record.open('a') as stream:
        stream.write(json.dumps(message) + '\n')
    if 'id' not in message:
        continue
    result = {}
    if method == 'initialize':
        result = {'userAgent': 'fixture'}
    elif method == 'mcpServerStatus/list':
        page = 0 if params.get('cursor') is None else 1
        entry = {'name': names[page], 'tools': {} if stage == 'advisor' else {'private': {}},
                 'resources': [], 'resourceTemplates': []}
        if scenario == 'mcp-leak' and stage == 'advisor':
            entry['tools'] = {'leaked': {}}
        result = {'data': [entry], 'nextCursor': 'page2' if page == 0 else None}
    elif method == 'hooks/list':
        result = {'data': [{'cwd': str(Path.cwd()), 'hooks': [] if scenario != 'hook-leak' else [{}],
                           'warnings': [], 'errors': []}]}
    elif method == 'thread/start':
        assert stage == 'advisor' and params['ephemeral'] is True
        assert params['baseInstructions'] == 'SOURCE_BASE_INSTRUCTIONS'
        base_instructions = params['baseInstructions']
        assert params['developerInstructions'] == ''
        result = {'thread': {'id': thread}, 'model': settings['model'],
                  'reasoningEffort': settings['model_reasoning_effort']}
    elif method == 'thread/inject_items':
        assert params['threadId'] == thread
        for item in params['items']:
            if item.get('type') in ('function_call_output', 'custom_tool_call_output'):
                assert catalog['truncation_policy']['limit'] >= len(json.dumps(item['output'], ensure_ascii=False).encode('utf-8'))
        (root / 'injected.json').write_text(json.dumps(params['items']))
    elif method == 'turn/start':
        assert params['threadId'] == thread
        assert params['outputSchema']['additionalProperties'] is False
        assert params['outputSchema']['properties']['kind']['enum'] == ['plan', 'correction', 'stop']
        if scenario == 'cancel':
            child = subprocess.Popen([sys.executable, '-c', 'import time;time.sleep(90)'])
            (root / 'child.pid').write_text(str(child.pid))
            time.sleep(90)
        if scenario == 'error':
            emit({'id': message['id'], 'error': {'code': -1, 'message': 'fixture error'}})
            continue
        result = {'turn': {'id': turn}}
        emit({'id': message['id'], 'result': result})
        if scenario in ('missing-env-event', 'missing-env-turn'):
            error = {'message': os.environ.get('CONSULT_FIXTURE_NATIVE_MESSAGE',
                     'Missing environment variable: `S2A_API_KEY`.'),
                     'additionalDetails': 'PRIVATE_NATIVE_VALUE', 'codexErrorInfo': 'other'}
            if scenario == 'missing-env-event':
                emit({'method': 'error', 'params': {'threadId': thread, 'turnId': turn,
                      'willRetry': False, 'error': error}})
            else:
                emit({'method': 'item/completed', 'params': {'threadId': thread, 'turnId': turn,
                      'item': {'type': 'agentMessage', 'phase': 'final_answer',
                               'text': json.dumps({'kind': 'plan', 'advice': 'Unaccepted advice.'})}}})
            emit({'method': 'turn/completed', 'params': {'threadId': thread,
                  'turn': {'id': turn, 'status': 'failed', 'error': error}}})
            continue
        trace = Path(os.environ['CODEX_ROLLOUT_TRACE_ROOT']) / 'rollout'
        trace.mkdir(parents=True, exist_ok=True)
        (trace / 'payloads').mkdir()
        request = {'model': params['model'], 'reasoning': {'effort': params['effort']},
                   'input': [{'type': 'additional_tools', 'role': 'developer', 'tools': []}]}
        if catalog.get('use_responses_lite') is True:
            request['input'].append({'type': 'message', 'role': 'developer',
                                     'content': [{'type': 'input_text', 'text': base_instructions}]})
        else:
            request['instructions'] = base_instructions
        request['input'] += [
            {'type': 'message', 'role': 'developer', 'content': [{'type': 'input_text', 'text': 'HOST_SKILLS'}]},
            {'type': 'message', 'role': 'user', 'content': [{'type': 'input_text', 'text': 'HOST_ENVIRONMENT'}]}]
        history_start = len(request['input'])
        request['input'] += json.loads((root / 'injected.json').read_text()) + [
            {'type': 'message', 'role': 'user', 'content': [{'type': 'input_text', 'text': params['input'][0]['text']}]}]
        if scenario == 'lost-context':
            request['input'].pop(history_start)
        if scenario == 'changed-context':
            request['input'][history_start]['role'] = 'assistant'
        if scenario == 'changed-text':
            request['input'][history_start]['content'][0]['text'] = 'constraint silently rewritten'
        if scenario == 'lost-base':
            request['input'].pop(1)
        if scenario == 'changed-base':
            request['input'][1]['content'][0]['text'] = 'changed base instructions'
        if scenario == 'base-role':
            request['input'][1]['role'] = 'user'
        if scenario == 'base-reordered':
            request['input'].insert(history_start, request['input'].pop(1))
        if scenario == 'nonlite-lost-base':
            request.pop('instructions')
        if scenario == 'nonlite-changed-base':
            request['instructions'] = 'changed base instructions'
        if scenario == 'lost-guidance':
            request['input'].pop(-2)
        if scenario == 'changed-guidance':
            request['input'][-2]['content'][0]['text'] = 'changed consultation guidance'
        if scenario == 'guidance-role':
            request['input'][-2]['role'] = 'user'
        if scenario == 'guidance-reordered':
            request['input'].insert(history_start, request['input'].pop(-2))
        if scenario == 'lost-invocation':
            request['input'].pop()
        if scenario == 'changed-invocation':
            request['input'][-1]['content'][0]['text'] = 'changed consultation invocation'
        if scenario == 'invocation-role':
            request['input'][-1]['role'] = 'developer'
        if scenario == 'invocation-reordered':
            request['input'].insert(-2, request['input'].pop())
        if scenario == 'changed-agent-content':
            agent = next(value for value in request['input'] if value['type'] == 'agent_message')
            agent['content'][1]['encrypted_content'] = 'modified-opaque-bytes'
        for value in request['input']:
            value.pop('internal_chat_message_metadata_passthrough', None)
            if value.get('type') in ('function_call_output', 'custom_tool_call_output') and isinstance(value.get('output'), list):
                value['output'] = [block for block in value['output'] if block != {'type': 'input_text', 'text': ''}]
            content = value.get('content', value.get('output'))
            if not isinstance(content, list):
                continue
            images = [block for block in content if block.get('type') == 'input_image']
            if not images:
                continue
            if catalog.get('use_responses_lite') is True or scenario.startswith('image-omit-'):
                for block in images:
                    block.pop('detail', None)
            if scenario == 'image-changed':
                images[0]['image_url'] = 'data:image/png;base64,CHANGED'
            elif scenario == 'image-dropped':
                content.remove(images[0])
            elif scenario == 'image-reordered':
                first, last = content.index(images[0]), content.index(images[-1])
                content[first], content[last] = content[last], content[first]
            elif scenario == 'image-detail-changed':
                images[0]['detail'] = 'low'
        if scenario == 'wrong-model':
            request['model'] = 'wrong-model'
        if scenario == 'wrong-effort':
            request['reasoning']['effort'] = 'max'
        if scenario == 'tools':
            request['input'][0]['tools'] = [{'name': 'shell'}]
        if scenario == 'top-tools':
            request['tools'] = []
            request['input'].pop(0)
        if scenario == 'omitted-lite-tools':
            request['input'].pop(0)
        if scenario == 'nonempty-top-tools':
            request['tools'] = [{'name': 'shell'}]
        if scenario == 'missing-inventory':
            request['input'] = []
        (trace / 'payloads/1.json').write_text(json.dumps(request, ensure_ascii=False), encoding='utf-8')
        event = {'thread_id': thread, 'payload': {'type': 'inference_started',
                 'request_payload': {'path': 'payloads/1.json'}}}
        if scenario != 'no-trace':
            (trace / 'events.jsonl').write_text(json.dumps(event) + '\n')
        if scenario == 'earlier-mismatch':
            request['reasoning']['effort'] = 'max'
            (trace / 'payloads/1.json').write_text(json.dumps(request, ensure_ascii=False), encoding='utf-8')
            request['reasoning']['effort'] = params['effort']
            (trace / 'payloads/2.json').write_text(json.dumps(request, ensure_ascii=False), encoding='utf-8')
            event['payload']['request_payload']['path'] = 'payloads/2.json'
            with (trace / 'events.jsonl').open('a') as stream:
                stream.write(json.dumps(event) + '\n')
        if scenario in ('retry-event', 'terminal-event', 'wrong-error-thread'):
            emit({'method': 'error', 'params': {'threadId': 'wrong-thread' if scenario == 'wrong-error-thread' else thread,
                  'turnId': turn, 'willRetry': scenario == 'retry-event',
                  'error': {'message': 'PRIVATE_NATIVE_ERROR', 'additionalDetails': 'PRIVATE_NATIVE_DETAILS',
                            'codexErrorInfo': {'responseStreamDisconnected': {'httpStatusCode': 503}}}}})
        advice = {'kind': scenario if scenario in ('plan', 'correction', 'stop') else 'plan',
                  'advice': '保留最早约束，并执行下一项修改。'}
        text = json.dumps(advice)
        if scenario == 'empty':
            text = ''
        if scenario == 'bad-output':
            text = json.dumps({'kind': 'plan', 'advice': 'a', 'other': 'b'})
        emit({'method': 'item/completed', 'params': {'threadId': thread, 'turnId': turn,
              'item': {'type': 'agentMessage', 'phase': 'final_answer', 'text': text}}})
        if scenario == 'tool-request':
            emit({'id': 991, 'method': 'item/tool/call', 'params': {}})
        if scenario == 'orphan':
            child = subprocess.Popen([sys.executable, '-c', 'import time;time.sleep(90)'])
            (root / 'child.pid').write_text(str(child.pid))
        emit({'method': 'turn/completed', 'params': {'threadId': thread,
              'turn': {'id': turn, 'status': 'interrupted' if scenario == 'abort' else
                       'failed' if scenario == 'overflow' else 'completed',
                       'error': {'message': 'context overflow'} if scenario == 'overflow' else None}}})
        if scenario == 'orphan':
            sys.exit(0)
        continue
    else:
        raise AssertionError(method)
    emit({'id': message['id'], 'result': result})
