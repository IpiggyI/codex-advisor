# Codex Advisor

Codex Advisor is a Codex-only fork of
[Sol Advisor](https://github.com/DannyMac180/sol-advisor).
The primary implements the main line itself. Two native entries help:
`ca_explorer` returns read-only evidence, and `ca_advisor` gives independent
acceptance at the primary's own model and effort. Your primary model and reasoning
effort remain your choice.

Version 0.4.0 supplies those two entries, a route gate that reads structured
spawn arguments, a dispatch check, and zero-argument process consultation for the
interactive primary. See the [Chinese version manual](docs/releases/0.4.0.html)
for a complete guide.

## Install

Use Codex with plugins, native custom agents, MCP, and hooks; Python 3.11 or
later; a POSIX shell; and `jq`. On Windows, the hooks and the MCP server start
through `sh`, so Git for Windows' `bin` directory, for example
`C:\Program Files\Git\bin`, must be on PATH; see
[Windows launch](docs/agents/plugin-maintenance.md#windows-launch). Consultation
on Windows also needs the native `codex.exe`; see
[plugin maintenance](docs/agents/plugin-maintenance.md#process-consultation-component).
To verify requests stored in compressed trace shards, consultation uses the system
`libzstd` on POSIX and the native `libzstd.dll` bundled with Git for Windows.
Advisor inheritance, the route gate, and the dispatch check are qualified on Codex
0.177.3. Host schema or cache-layout changes need renewed qualification rather than
an assumed compatibility guarantee. The consultant runs the caller's model, so that
model must be in the bundled catalog of the Codex executable that consultation uses.

For a provider configured with `env_key = "S2A_API_KEY"`, start Codex with that
variable available. The plugin explicitly forwards it to the consultation MCP
process. Other credential environment names need their own `env_vars` declaration
in the plugin source and an update; ordinary MCP startup does not inherit them.
See [authentication and diagnostics](docs/agents/plugin-maintenance.md#process-consultation-component).

~~~sh
codex plugin marketplace add https://github.com/IpiggyI/codex-advisor.git
codex plugin add codex-advisor@codex-advisor
plugin_dir="$(codex plugin list --json | jq -r '.installed[] | select(.pluginId == "codex-advisor@codex-advisor") | .source.path')"
test -n "$plugin_dir" && test "$plugin_dir" != null && test -d "$plugin_dir" && test -f "$plugin_dir/scripts/install-agents.sh" && sh "$plugin_dir/scripts/install-agents.sh"
sh "$plugin_dir/scripts/install-agents.sh" --check
~~~

The companion installer writes `ca-explorer.toml` and `ca-advisor.toml` under
`$CODEX_HOME/agents`, or `~/.codex/agents` when unset. It overwrites this plugin's differing files and
deletes nothing. It leaves unrelated agents and primary configuration alone.
Installed entries are not hand-edited.

Start a fresh interactive task and review the plugin's three hooks in `/hooks`.
Installing or enabling a plugin does not trust hooks. Until you trust them, the
host skips them and shows a startup warning. Confirm that the task exposes
`codex-advisor:orchestration`, the native entries, and the `codex_advisor` MCP
server's `process_consultation` tool. These are separate discovery checks.

For development, substitute the checkout's absolute path for the marketplace
URL and use a temporary `CODEX_HOME`; do not point the real installation at
unreleased working-tree changes.

## Use

~~~text
Use $codex-advisor:orchestration to implement and verify this feature.
~~~

The primary owns goals, decomposition, implementation, and acceptance within your
scope, reserved decisions, and resource limits. It spawns `ca_explorer` for reading
that is wide, splits into independent parallel parts, or is needed only for its
conclusion, and checks the returned citations itself. High-risk delivery and
explicit review requests also get a fresh `ca_advisor` review after the primary's
own checks; other work completes after those checks.

| Entry | Dial |
|---|---|
| `ca_explorer` | `gpt-6-luna[xhigh*, max]`; the caller passes `reasoning_effort` |
| `ca_advisor` | the primary's model and effort; a spawn may raise the effort, never lower it |

The [routing profile](plugins/codex-advisor/skills/orchestration/references/routing-profile.md)
holds these dials and the effort order. Spawn each entry in a fresh thread with
its own `task_name` and `fork_turns: none`; independent spawns may run in parallel.

## Route gate and dispatch check

`PreToolUse` checks every `ca_*` spawn from its structured arguments: a shipped
entry, a nonempty `task_name` and `message`, `fork_turns: none`, an Explorer effort
inside its dial, and an Advisor model or effort that matches or exceeds the
primary's last recorded dial. A follow-up or message to a `ca_*` thread is denied.
Every denial names the legal values; non-plugin spawns pass through.

On a matching `ca_*` dispatch, `PostToolUse` adds one confirmation line:

~~~text
Codex Advisor: {role} identity, model, and effort match the host record at {model}[{effort}]; working directory and permissions were not checked.
~~~

A mismatch or missing evidence adds a pending message with the expected and actual
values. No message means the hook did not run, for example because it is untrusted
in `/hooks`; then run the inspector in
[native operations](plugins/codex-advisor/skills/orchestration/references/operations.md#check-the-dispatch-evidence).
Hook failures or untrusted hooks cannot enforce the gate, and the hooks keep no
state.

## Independent acceptance

The acceptance packet names the review scope, the actual changes, the primary's
verification, and permissions. The Advisor labels each finding `blocking`,
`suggestion`, or `rare`; the primary grades it. Only `blocking` findings return
to rework, one change gets at most two review rounds, and a spot that stays
`blocking` in two consecutive rounds stops patching. See
[independent acceptance](plugins/codex-advisor/skills/orchestration/references/independent-acceptance.md).
Read-only entry instructions do not prove enforced isolation; the host may apply
broader permissions.

## Process consultation and posture

Only an interactive primary consults. `SessionStart` injects the posture and
adoption blocks into it, also on resume; a lane started by `codex exec` and a
native entry get no posture. Call `process_consultation` with `{}`. It
reconstructs the caller's effective context from the host record, and a fresh
consultant without tools, running the caller's model and effort, returns a `plan`,
`correction`, or `stop`. A native entry that calls it gets an explicit failure. A
failed consultation returns an explicit failure, never fabricated advice. See the
[canonical posture](plugins/codex-advisor/skills/orchestration/references/consult-posture.md).

Create `$CODEX_HOME/codex-advisor/consultation-off` to switch consultation off.
The component derives the caller's `CODEX_HOME` from its versioned plugin cache
location. WSL and Windows each have their own `CODEX_HOME` and marker.
While the marker exists, every call returns `code=switched_off` with
`consultationDisabled=true`, without reading a rollout, starting a native process,
or reading or writing failure counts. Delete the marker to enable consultation
without restarting the MCP process. A thread that receives this result stops
calling for the rest of that thread; only new threads resume after deletion.

## Check and update

After the release is pushed, run on each installation:

~~~sh
codex plugin marketplace upgrade codex-advisor
codex plugin remove codex-advisor@codex-advisor
codex plugin add codex-advisor@codex-advisor
plugin_dir="$(codex plugin list --json | jq -r '.installed[] | select(.pluginId == "codex-advisor@codex-advisor") | .source.path')"
sh "$plugin_dir/scripts/install-agents.sh"
sh "$plugin_dir/scripts/install-agents.sh" --check
~~~

Open a fresh interactive task and review `/hooks` again when hook definitions
change. Trust belongs to the current hook hash; an update cannot grant it.
WSL and Windows are separate installations. Use the matching native Codex and
home for each; Windows shell examples require Git Bash and its dependencies.

The installer deletes nothing, so an upgrade leaves every former entry file in
place. The route gate denies spawns of the former `ca_*` names; the older
`codex-advisor-*` entries fall outside it. Remove them all on each side:

~~~sh
agents="${CODEX_HOME:-$HOME/.codex}/agents"
for name in explorer-mainstay-m explorer-mainstay-h explorer-crux-m explorer-crux-h explorer-rescue \
    worker-mainstay-m worker-mainstay-h worker-crux-m worker-crux-h worker-rescue-m worker-rescue-h \
    advisor-mainstay-m advisor-mainstay-h advisor-crux-m advisor-crux-h advisor-rescue-m advisor-rescue-h \
    advisor-mainstay advisor-crux advisor-rescue worker-rescue \
    explorer-light explorer-standard-m explorer-standard-h explorer-senior \
    worker-light worker-standard-m worker-standard-h worker-senior \
    advisor-light advisor-standard advisor-senior; do
  rm -f "$agents/ca-$name.toml"
done
for name in luna-explorer luna-implementer sol-explorer sol-implementer \
    astra-explorer astra-implementer astra-reviewer astra-advisor; do
  rm -f "$agents/codex-advisor-$name.toml"
done
~~~

`--check` reports differing or missing templates without writing. For a
targeted metadata investigation:

~~~sh
sh "$plugin_dir/scripts/inspect-agent-runtime.sh" --agent ca_explorer --effort <the effort you passed> <thread-id>
sh "$plugin_dir/scripts/inspect-agent-runtime.sh" --agent ca_advisor <thread-id>
~~~

For `ca_advisor`, the inspector reads the expected dial from the parent session;
pass `--effort` only when the spawn raised the effort. Maintainers find verification groups, live route
checks, native scenarios, and installer and hook internals in
[plugin maintenance](docs/agents/plugin-maintenance.md). Route checks establish
observed dispatch, not quality, cost, or stability.

## Attribution

The upstream author writes [**Attention Heads**](https://attentionheads.substack.com/?utm_source=github&utm_medium=readme&utm_campaign=sol-advisor)
and the **Agentic Engineering Field Notes** series on AI and agentic engineering.
[Subscribe](https://attentionheads.substack.com/subscribe?utm_source=github&utm_medium=readme&utm_campaign=sol-advisor).
The original MIT attribution remains in [LICENSE](LICENSE).
