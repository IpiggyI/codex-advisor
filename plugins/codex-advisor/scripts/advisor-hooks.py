#!/usr/bin/env python3
"""Inject posture, check routing before calls, and verify native dispatches."""

import json
from pathlib import Path
import posixpath
import re
import sys
import time
import tomllib

sys.dont_write_bytecode = True
from consult_context import Failure, load_profile

PLUGIN = Path(__file__).resolve().parent.parent
REFERENCES = PLUGIN / 'skills/orchestration/references'
WAIT_SECONDS = 2
SPAWN = 'collaborationspawn_agent'
CONTINUE = {'collaborationfollowup_task', 'collaborationsend_message'}


class Pending(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise Pending(reason)


def header(path):
    with path.open(encoding='utf-8') as stream:
        row = json.loads(stream.readline())
    require(row.get('type') == 'session_meta' and isinstance(row.get('payload'), dict),
            'Session identity evidence is missing.')
    return row['payload']


def parent(event):
    path = Path(event.get('transcript_path', ''))
    require(path.is_absolute(), 'The host transcript path is missing.')
    meta = header(path)
    require(meta.get('id') and meta.get('session_id', meta['id']) == event.get('session_id'),
            'The host session identity conflicts with its transcript.')
    return path, meta


def posture(event):
    if event.get('agent_id') or event.get('agent_type'):
        return None
    _, meta = parent(event)
    # Only an interactive primary consults: lanes started by `codex exec` and native delegates get no posture.
    if (meta.get('source') == 'exec' or meta.get('parent_thread_id') or meta.get('agent_role') or
            isinstance(meta.get('source'), dict)):
        return None
    canonical = (REFERENCES / 'consult-posture.md').read_text(encoding='utf-8')
    blocks = []
    for name in ('reduced', 'adoption'):
        matches = re.findall(r'<!-- consult-posture:' + name + r':start -->.*?<!-- consult-posture:' +
                             name + r':end -->', canonical, re.S)
        require(len(matches) == 1, 'The canonical posture block is missing or ambiguous.')
        blocks.append(matches[0])
    return '\n\n'.join(blocks)


def shipped(name):
    entries = {}
    for path in sorted((PLUGIN / 'agents').glob('*.toml')):
        entry = tomllib.loads(path.read_text(encoding='utf-8'))
        require(entry.get('name') not in entries, 'Shipped templates repeat an entry name.')
        entries[entry.get('name')] = entry
    require(name in entries, f'{name} is not a shipped entry; spawn one of: {", ".join(sorted(entries))}.')
    return entries[name]


def rank(effort):
    _, order, aliases = load_profile(PLUGIN)
    value = aliases.get(effort, effort)
    require(value in order, f'Effort {effort!r} is outside the effort order {" < ".join(order)}.')
    return order.index(value)


def primary_dial(event, before_call):
    """Return the primary's model and effort from its last turn_context before this call."""
    path, _ = parent(event)
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    call_id = event.get('tool_use_id')
    require(isinstance(call_id, str) and call_id, 'The host tool call identity is missing.')
    calls = [(index, row['payload']) for index, row in enumerate(rows)
             if row.get('type') == 'response_item' and row['payload'].get('type') == 'function_call'
             and row['payload'].get('call_id') == call_id]
    require(len(calls) == 1, 'The current tool call must appear exactly once in the host transcript.')
    index, call = calls[0]
    require(call.get('namespace') == 'collaboration' and
            'collaboration' + call.get('name', '') == event['tool_name'] and
            json.loads(call.get('arguments', 'null')) == event['tool_input'],
            'The host tool call conflicts with the hook input.')
    if before_call:
        later = rows[index + 1:]
        require(not any(row.get('type') in ('turn_context', 'compacted') or
                        (row.get('type') == 'event_msg' and row['payload'].get('type') in
                         ('task_started', 'task_complete', 'turn_aborted')) for row in later),
                'The host turn or history changed after this call.')
        require(not any(row.get('type') == 'response_item' and
                        row['payload'].get('type') == 'function_call_output' and
                        row['payload'].get('call_id') == call_id for row in later),
                'This tool call has already completed.')
    turns = [i for i, row in enumerate(rows[:index]) if row.get('type') == 'turn_context']
    require(isinstance(event.get('turn_id'), str) and event['turn_id'] and turns and
            rows[turns[-1]]['payload'].get('turn_id') == event['turn_id'],
            'The current turn must match the host transcript before this call.')
    require(not any(row.get('type') == 'event_msg' and row['payload'].get('type') in
                    ('task_started', 'task_complete', 'turn_aborted') for row in rows[turns[-1] + 1:index]),
            'The host turn changed before this call.')
    turn = rows[turns[-1]]['payload']
    require(isinstance(turn.get('model'), str) and turn['model'] and
            isinstance(turn.get('effort'), str) and turn['effort'],
            'The primary model or effort is missing from the host transcript.')
    return turn['model'], turn['effort']


def child_path(meta):
    source = meta.get('source')
    if not isinstance(source, dict):
        return None
    return source.get('subagent', {}).get('thread_spawn', {}).get('agent_path')


def find_child(root, parent_id, task):
    matches = []
    for path in root.rglob('*.jsonl'):
        try:
            meta = header(path)
        except (OSError, ValueError, Pending):
            continue
        if meta.get('parent_thread_id') == parent_id and child_path(meta) == task:
            matches.append(path)
    require(len(matches) <= 1, 'Child session evidence is ambiguous for this parent and task path.')
    require(matches, 'Child session evidence is not yet available for this parent and task path.')
    return matches[0]


def actual(path, role, parent_id, session_id, task):
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    headers = [row['payload'] for row in rows if row.get('type') == 'session_meta']
    require(len(headers) == 1 and headers[0].get('agent_role') == role and headers[0].get('id'),
            'Child entry identity is missing or conflicting.')
    meta = headers[0]
    require(meta.get('parent_thread_id') == parent_id and meta.get('session_id') == session_id and
            child_path(meta) == task, 'Child parent, session, or task identity conflicts.')
    spawn = meta['source']['subagent']['thread_spawn']
    require(spawn.get('parent_thread_id', parent_id) == parent_id and
            spawn.get('agent_role', role) == role, 'Child source identity conflicts with its header.')
    turns = [row['payload'] for row in rows if row.get('type') == 'turn_context']
    require(turns, 'Child model and effort evidence is not yet available.')
    models, efforts = set(), set()
    for turn in turns:
        require(isinstance(turn.get('model'), str) and turn['model'] and
                isinstance(turn.get('effort'), str) and turn['effort'],
                'Child model or effort evidence is missing.')
        models.add(turn['model'])
        efforts.add(turn['effort'])
    require(len(models) == len(efforts) == 1, 'Child model or effort evidence conflicts across turns.')
    return next(iter(models)), next(iter(efforts))


def observe(root, parent_id, task, role, session_id):
    deadline = time.monotonic() + WAIT_SECONDS
    while True:
        try:
            return actual(find_child(root, parent_id, task), role, parent_id, session_id, task)
        except (Pending, OSError, ValueError):
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.1)


def dispatch(event):
    arguments = event.get('tool_input')
    require(isinstance(arguments, dict), 'Native spawn arguments are unavailable.')
    role = arguments.get('agent_type', '')
    if not isinstance(role, str) or not role.startswith('ca_'):
        return None
    entry = shipped(role)
    if 'model' in entry:
        effort = entry.get('model_reasoning_effort') or arguments.get('reasoning_effort')
        require(isinstance(effort, str) and effort, f'{role} was spawned without reasoning_effort.')
        dial = (entry['model'], effort)
    else:
        dial = primary_dial(event, before_call=False)
    response = event.get('tool_response')
    if isinstance(response, str):
        response = json.loads(response)
    require(isinstance(response, dict), 'Native spawn response is unavailable.')
    task = response.get('task_name')
    require(isinstance(task, str) and task.startswith('/') and
            task.rsplit('/', 1)[-1] == arguments.get('task_name'),
            'Native spawn response does not identify the requested task path.')
    path, meta = parent(event)
    roots = [p for p in path.parents if p.name == 'sessions']
    require(len(roots) == 1, 'The host transcript is outside the qualified sessions layout.')
    model, effort = observe(roots[0], meta['id'], task, role, event['session_id'])
    if 'model' in entry:
        require((model, effort) == dial,
                f'Native dispatch {role} expected {dial[0]}[{dial[1]}] but observed {model}[{effort}].')
    else:
        require(model == dial[0] and rank(effort) >= rank(dial[1]),
                f'Native dispatch {role} expected the primary model {dial[0]} at effort {dial[1]} or higher '
                f'but observed {model}[{effort}].')
    return (f'Codex Advisor: {role} identity, model, and effort match the host record at {model}[{effort}]; '
            'working directory and permissions were not checked.')


def check_spawn(event, arguments):
    role = arguments['agent_type']
    entry = shipped(role)
    require(isinstance(arguments.get('task_name'), str) and arguments['task_name'].strip(),
            'Give each spawn a nonempty task_name of its own.')
    require(isinstance(arguments.get('message'), str) and arguments['message'],
            'Spawn with a nonempty message that carries the packet.')
    require(arguments.get('fork_turns') == 'none', f'Spawn {role} with fork_turns: none.')
    model, effort = arguments.get('model'), arguments.get('reasoning_effort')
    if 'model' in entry:
        rows = load_profile(PLUGIN)[0]
        require(role in rows, f'The routing profile has no dial for {role}.')
        allowed = rows[role][1]
        require(model in (None, entry['model']), f'{role} runs {entry["model"]}; omit model.')
        require(effort in allowed, f'{role} takes reasoning_effort {" or ".join(allowed)}; got {effort!r}.')
        return
    if model is None and effort is None:
        return
    primary_model, primary_effort = primary_dial(event, before_call=True)
    require(model in (None, primary_model), f'{role} runs the primary model {primary_model}; omit model.')
    if effort is not None:
        floor = rank(primary_effort)
        order = load_profile(PLUGIN)[1]
        require(rank(effort) >= floor,
                f'{role} effort {effort!r} is below the primary effort {primary_effort}; omit reasoning_effort '
                f'or pass one of: {", ".join(order[floor:])}.')


def target_thread(event, target):
    require(isinstance(target, str) and target.strip(), 'A native target is required.')
    path, meta = parent(event)
    roots = [p for p in path.parents if p.name == 'sessions']
    require(len(roots) == 1, 'The host transcript is outside the qualified sessions layout.')
    caller_path = child_path(meta) or '/root'
    task = posixpath.normpath(target if target.startswith('/') else caller_path + '/' + target)
    matches = []
    for candidate in roots[0].rglob('*.jsonl'):
        try:
            child = header(candidate)
        except (OSError, ValueError, Pending):
            continue
        if child.get('session_id', child.get('id')) != event.get('session_id'):
            continue
        if child.get('id') == target or (child_path(child) or '/root') == task:
            matches.append(child)
    require(len(matches) == 1, 'The target must resolve to exactly one thread in this host session.')
    return matches[0]


def target_entry(meta):
    entry = meta.get('agent_role')
    source = meta.get('source')
    if meta.get('parent_thread_id') or isinstance(source, dict):
        require(isinstance(entry, str) and entry, 'Target entry identity is missing.')
        require(isinstance(source, dict), 'Target source identity is missing.')
        spawn = source.get('subagent', {}).get('thread_spawn', {})
        require(spawn.get('agent_role', entry) == entry, 'Target entry and source identity conflict.')
    return entry if isinstance(entry, str) else ''


def route_gate(event):
    arguments = event.get('tool_input')
    require(isinstance(arguments, dict), 'Native tool arguments are unavailable.')
    if event['tool_name'] == SPAWN:
        role = arguments.get('agent_type', '')
        if isinstance(role, str) and role.startswith('ca_'):
            check_spawn(event, arguments)
        return None
    role = target_entry(target_thread(event, arguments.get('target')))
    require(not role.startswith('ca_'),
            f'{role} threads take no follow-up; spawn a fresh {role} thread with its own task_name.')
    return None


def main():
    event = json.load(sys.stdin)
    kind = event.get('hook_event_name')
    if kind not in ('SessionStart', 'PostToolUse', 'PreToolUse'):
        return
    if kind == 'PostToolUse' and event.get('tool_name') != SPAWN:
        return
    if kind == 'PreToolUse' and event.get('tool_name') not in {SPAWN, *CONTINUE}:
        return
    try:
        context = (posture(event) if kind == 'SessionStart' else
                   route_gate(event) if kind == 'PreToolUse' else dispatch(event))
    except (Pending, Failure, OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        reason = (str(error) if isinstance(error, (Pending, Failure))
                  else 'Hook input or runtime evidence could not be read.')
        if kind == 'PreToolUse':
            print(json.dumps({'hookSpecificOutput': {'hookEventName': kind, 'permissionDecision': 'deny',
                              'permissionDecisionReason': 'Codex Advisor route check: ' + reason}}))
            return
        context = 'Codex Advisor: affected work remains pending. ' + reason
    if context:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': kind, 'additionalContext': context}}))


if __name__ == '__main__':
    main()
