#!/usr/bin/env python3
"""Classify process-consultation failures with code `trace`. Prints counts and per-failure
metadata only (session id, date, versions, plugin message), never conversation content.

Usage: python3 trace_failures.py [--since YYYY/MM/DD] SIDE=SESSIONS_DIR ...
Call/result pairing mirrors ../../sibling-alignment-review/evidence/session_stats.py so the
total reconciles with its `fail:trace` counts.
"""
import argparse
import collections
import glob
import json
import os
import re

# Fixed before reading any failure row. Keys are the plugin's own `trace` messages
# (every version from 0.3.0 to 0.3.13, from git history).
DRIFT = 'format drift'
READER = 'format drift (reader capability)'
REAL = 'real inconsistency'
UNKNOWN = 'undetermined'
CLASSES = {
    'Actual inference request path is missing.':
        (DRIFT, 'the reference has no file path; the host writes sharded references, read from 0.3.13'),
    'Invalid sharded native inference request reference.': (DRIFT, 'reference shape the reader rejects'),
    'Invalid native inference request reference.': (DRIFT, 'reference shape the reader rejects'),
    'Invalid native trace payload reference.': (DRIFT, 'reference shape the reader rejects'),
    'Invalid native trace payload parts.': (DRIFT, 'reference shape the reader rejects'),
    'Invalid native trace payload fragments.': (DRIFT, 'reference shape the reader rejects'),
    'Invalid compressed native trace shard.': (DRIFT, 'shard encoding the reader rejects'),
    'Incomplete record in sealed native trace shard.': (DRIFT, 'shard encoding the reader rejects'),
    'Invalid record ID in native trace shard.': (DRIFT, 'shard encoding the reader rejects'),
    'Unexpected data after native trace shard.': (DRIFT, 'shard encoding the reader rejects'),
    'Zstandard is unavailable for native inference request verification.': (READER, 'decoder library missing'),
    'Could not initialize native trace decompression.': (READER, 'decoder library failed'),
    'Could not set the native trace compression window.': (READER, 'decoder library failed'),
    'Actual inference request capture is incomplete.': (REAL, 'the host marked its own capture incomplete'),
    'Unexpected inference thread in consultation trace.':
        (UNKNOWN, 'another thread ran inference, or the thread field changed meaning'),
    'No actual inference request trace was recorded.':
        (UNKNOWN, 'no inference ran, or trace files moved or were renamed'),
    'Actual inference request payload is unavailable.': (UNKNOWN, 'payload file missing: flush race or layout change'),
    'Actual inference request record is unavailable in native trace shard.':
        (UNKNOWN, 'record missing: flush race or layout change'),
    'Actual inference request payload could not be read.': (UNKNOWN, 'payload unreadable'),
    'Actual inference request payload is not a JSON object.': (UNKNOWN, 'payload not an object'),
}

CONSULT_IN_CODE = re.compile(r'mcp__codex_advisor__process_consultation\(')
RESULT_OK = re.compile(r'(?:\n\n|\\n\\n)(plan|correction|stop) \| gpt-[\w.-]+\[\w+\]')
RESULT_OK_JSON = re.compile(r'"kind"\s*:\s*"(plan|correction|stop)"')
RESULT_FAIL = re.compile(r'Consultation failed: ([\s\S]{0,400}?)(?:\\+n|\n)Code: (\w+)([\s\S]{0,800})')
RESULT_FAIL_JSON = re.compile(r'"status"\s*:\s*"failed"[\s\S]{0,400}?"code"\s*:\s*"(\w+)"')
JSON_MESSAGE = re.compile(r'"message"\s*:\s*"((?:[^"\\]|\\.)*)"')
PLUGIN_VERSION = re.compile(r'codex-advisor(?:/|\\\\|\\)+codex-advisor(?:/|\\\\|\\)+(\d+\.\d+\.\d+)')
DETAIL_KEYS = ('stage', 'hostVersion', 'recordIndex', 'type')


def text(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return '\n'.join(text(item) for item in value)
    if isinstance(value, dict):
        return text(value.get('text') or value.get('content') or value.get('output') or '')
    return ''


def failures(body):
    found = []
    for message, code, details in RESULT_FAIL.findall(body):
        # The third failure appends the disable notice on a new line; the plugin message is the first line.
        found.append((code, re.split(r'\\+n|\n', message)[0], details))
    for match in RESULT_FAIL_JSON.finditer(body):
        window = body[max(0, match.start() - 600):match.end() + 600]
        message = JSON_MESSAGE.search(window)
        found.append((match[1], re.split(r'\\+n|\n', message[1])[0] if message else '?', window))
    return found


def detail_fields(window):
    # Details follow the code inside an escaped JSON string; read the allowlisted scalars only.
    fields = {}
    for key in DETAIL_KEYS + ('phase',):
        match = re.search(r'\\*"%s\\*"\s*:\s*(?:\\*"([^"\\]+)|(\d+))' % key, window)
        if match:
            fields[key] = match[1] or int(match[2])
    return fields


def scan(side, path, out):
    rows = []
    with open(path, encoding='utf-8', errors='replace') as stream:
        raw = stream.read()
    for line in raw.splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
    if not rows or rows[0].get('type') != 'session_meta':
        return
    meta = rows[0]['payload']
    group = 'dev' if 'codex-advisor' in meta.get('cwd', '') else 'use'
    source = 'exec' if meta.get('source') == 'exec' else 'interactive+subagent'
    versions = sorted(set(PLUGIN_VERSION.findall(raw)))
    calls, outputs, waits = {}, collections.defaultdict(list), {}
    for row in rows:
        payload = row.get('payload') or {}
        if row.get('type') != 'response_item':
            continue
        kind = payload.get('type')
        if kind == 'function_call':
            if payload.get('namespace') == 'mcp__codex_advisor' and payload.get('name') == 'process_consultation':
                calls[payload.get('call_id')] = 1
            elif payload.get('name') == 'wait':
                try:
                    waits[payload.get('call_id')] = str(json.loads(payload.get('arguments', '')).get('cell_id'))
                except ValueError:
                    pass
        elif kind == 'custom_tool_call':
            found = len(CONSULT_IN_CODE.findall(payload.get('input', '')))
            if found:
                calls[payload.get('call_id')] = found
        elif kind in ('function_call_output', 'custom_tool_call_output'):
            outputs[payload.get('call_id')].append(text(payload.get('output')))
    cells = collections.defaultdict(list)
    for call_id, cell in waits.items():
        cells[cell].extend(outputs.get(call_id, []))
    for call_id, count in calls.items():
        body = '\n'.join(outputs.get(call_id, []))
        running = re.search(r'Script running with cell ID (\S+)', body)
        if running:
            body += '\n' + '\n'.join(cells.get(running[1], []))
        ok = RESULT_OK.findall(body) + RESULT_OK_JSON.findall(body)
        failed = failures(body)
        for code, message, details in failed[:max(0, count - len(ok))]:
            if code != 'trace':
                continue
            out.append({'side': side, 'session': meta.get('id'), 'date': os.path.basename(path)[8:18],
                        'group': group, 'source': source, 'cli': meta.get('cli_version'),
                        'plugin': versions, 'message': message, 'details': detail_fields(details)})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--since', default='2026/09/26')
    parser.add_argument('roots', nargs='+')
    args = parser.parse_args()
    out = []
    for spec in args.roots:
        side, root = spec.split('=', 1)
        for path in sorted(glob.glob(os.path.join(root, '**', 'rollout-*.jsonl'), recursive=True)):
            if os.path.relpath(path, root)[:10] >= args.since:
                scan(side, path, out)
    print('== total trace failures:', len(out))
    print('== by (group, source, month)')
    for key, count in sorted(collections.Counter((f['group'], f['source'], f['date'][:7]) for f in out).items()):
        print(' ', key, count)
    print('== by class')
    for key, count in sorted(collections.Counter(CLASSES.get(f['message'], (UNKNOWN, 'unlisted message'))[0]
                                                 for f in out).items()):
        print(' ', key, count)
    print('== by (message, plugin versions in session, cli)')
    for key, count in sorted(collections.Counter((f['message'], ','.join(f['plugin']), f['cli']) for f in out).items()):
        print(' ', key, count)
    print('== per failure')
    for f in out:
        label, basis = CLASSES.get(f['message'], (UNKNOWN, 'unlisted message'))
        print(' ', f['side'], f['date'], f['session'], f['group'], f['source'], 'cli', f['cli'],
              'plugin', ','.join(f['plugin']) or '?', '|', label, '|', f['message'], '|', basis, '|', f['details'])


if __name__ == '__main__':
    main()
