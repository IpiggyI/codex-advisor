# Native operations

Read this before spawning `ca_explorer` or `ca_advisor`. Resolve the scripts from
the installed skill:

~~~sh
skill_dir=<directory-containing-SKILL.md>
installer="$skill_dir/../../scripts/install-agents.sh"
runtime_inspector="$skill_dir/../../scripts/inspect-agent-runtime.sh"
~~~

## Check the entry

Before the first spawn of an entry in a task, run
`sh "$installer" --check-role explorer` or `--check-role advisor`. A failure leaves
that call pending until the companion installer reconciles the installation;
independent work may continue.

## Spawn

~~~text
agent_type: ca_explorer
fork_turns: none
task_name: trace_config_loading
reasoning_effort: <effort from the routing profile>
message: <Explorer packet>
~~~

- `ca_explorer` takes `reasoning_effort` on every spawn, from its dial in the
  [routing profile](routing-profile.md).
- `ca_advisor` takes no `model`; it runs your model and effort. Pass
  `reasoning_effort` only to raise the effort; a lower one is refused.
- Every call opens a fresh thread with its own `task_name`. Continuing an
  existing `ca_` thread is refused; spawn a new one.
- Installed entries are written only by the companion installer. Do not edit
  entry files or primary settings to change a dial.

## Check the dispatch evidence

The `PostToolUse` hook adds one line to each `ca_` spawn: a confirmation, or a
pending message that names expected and actual values. No line means the hook did
not run, for example because it is untrusted in `/hooks`; then run the inspector:

~~~sh
sh "$runtime_inspector" --agent ca_explorer --effort <dispatched-effort> <native-thread-id>
sh "$runtime_inspector" --agent ca_advisor [--effort <raised-effort>] <native-thread-id>
~~~

A failed or absent check leaves the work that rests on that thread pending.
Never infer actual settings from a role's self-report.

## Schedule within capacity

Establish available slots from host limits and active agents. Independent
Explorer questions may run in parallel; claim parallel execution only when native
events show overlapping lifetimes.

## Observe permissions

Both entries request read-only access, and the host may reapply broader parent
permissions. Record the actual sandbox policy and permission profile, and compare
scoped files before and after. Under broader permissions, proceed only when hard
isolation is not required and scoped state confirms no mutation; report behavioral
read-only operation. Observed mutation or required
isolation that is unavailable prevents the affected acceptance. Unchanged scoped
files do not establish absence of writes outside that scope.
