"""Summarize the 05 live dispatch: IDs, dials, call shapes, and Codex Advisor hook lines only."""
import json, re, sys
from pathlib import Path
home = Path(sys.argv[1]); parent_id = sys.argv[2]
rows_of = lambda p: [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
parent = [p for p in (home / 'sessions').rglob(f'rollout-*-{parent_id}.jsonl')]
assert len(parent) == 1
prow = rows_of(parent[0])
print('parent source:', prow[0]['payload'].get('source'))
print('parent dials:', [(r['payload'].get('model'), r['payload'].get('effort')) for r in prow if r['type'] == 'turn_context'])
calls = [r['payload'] for r in prow if r['type'] == 'response_item' and r['payload'].get('type') in ('function_call', 'custom_tool_call')]
for c in calls:
    args = c.get('arguments')
    shown = {}
    if c.get('name') == 'spawn_agent':
        a = json.loads(args); shown = {k: a[k] for k in ('agent_type', 'fork_turns', 'task_name', 'reasoning_effort', 'model') if k in a}
    print('call:', c.get('type'), c.get('namespace'), c.get('name'), c.get('call_id'), shown)
outs = [r['payload'] for r in prow if r['type'] == 'response_item' and r['payload'].get('type') in ('function_call_output', 'custom_tool_call_output')]
print('outputs:', len(outs))
text = json.dumps(prow)
for line in sorted(set(re.findall(r'Codex Advisor[^"\\]*', text))):
    print('hook line:', line)
print('blocked:', text.count('Tool call blocked by PreToolUse hook'))
for p in (home / 'sessions').rglob('*.jsonl'):
    r = rows_of(p)
    m = r[0]['payload']
    if m.get('parent_thread_id') != parent_id:
        continue
    turns = [(t['payload'].get('model'), t['payload'].get('effort')) for t in r if t['type'] == 'turn_context']
    spawn = m['source']['subagent']['thread_spawn']
    print('child:', m['id'], m.get('agent_role'), spawn.get('agent_path'), 'dials', turns,
          'sandbox', sorted({t['payload'].get('sandbox_policy', {}).get('type') for t in r if t['type'] == 'turn_context'}))
