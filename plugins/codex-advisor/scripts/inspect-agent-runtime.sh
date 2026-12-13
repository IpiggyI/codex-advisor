#!/bin/sh
# Emit only allowlisted routing metadata from one exact native subagent rollout.

set -eu

script_dir=$(CDPATH= cd "$(dirname "$0")" && pwd)

usage() {
  cat <<'EOF'
Usage: inspect-agent-runtime.sh [--sessions-dir DIR] [--agent NAME [--effort EFFORT]] THREAD_ID

Read the one rollout file whose filename ends with THREAD_ID and emit a compact JSON
object containing only safe routing metadata. Without --sessions-dir, the sessions
root is "$CODEX_HOME/sessions" when CODEX_HOME is already set, otherwise
"$HOME/.codex/sessions".

--agent NAME selects the shipped template whose name field equals NAME. When the
template pins a model, the expected model comes from the template. When the
template pins an effort, that is the expected effort; an omitted --effort is
accepted and a given --effort must equal the pin. When it pins none, --effort
EFFORT is required and is the expected effort. When the template pins no model,
the expected model and effort come from the parent rollout: its last turn_context
recorded before the child's session metadata. A given --effort then replaces
the expected effort. Allowed efforts are not judged here; the routing profile
does.

Role checks require observed model, effort, parent linkage, working directory, and
permissions. Without --agent, emit generic routing evidence. This inspector
does not certify host support, authorization, fresh invocation, task completion,
or enforced isolation. Compare thread IDs and invocation evidence separately.
EOF
}

fail() {
  printf '%s\n' "ERROR: $*" >&2
  exit 1
}

# Shipped templates keep name, model, and model_reasoning_effort as single-line
# top-level keys before any developer_instructions block. Stop scanning a file
# at the first line that opens a multi-line string (""").
toml_top_level() {
  awk -v key="$2" '
    index($0, "\"\"\"") { exit }
    index($0, key " = \"") == 1 {
      rest = substr($0, length(key) + 5)
      sub(/"[[:space:]]*$/, "", rest)
      print rest
      exit
    }
  ' "$1"
}

resolve_agent() {
  requested=$1
  agents_dir=$script_dir/../agents
  [ -d "$agents_dir" ] || fail "templates directory is unavailable."
  hits=0
  resolved_model=''
  pinned_effort=''
  for tmpl in "$agents_dir"/*.toml; do
    [ -f "$tmpl" ] || continue
    tmpl_name=$(toml_top_level "$tmpl" name)
    [ "$tmpl_name" = "$requested" ] || continue
    hits=$((hits + 1))
    [ "$hits" -eq 1 ] || fail "multiple templates named $requested."
    resolved_model=$(toml_top_level "$tmpl" model)
    pinned_effort=$(toml_top_level "$tmpl" model_reasoning_effort)
  done
  [ "$hits" -eq 1 ] || fail "unknown agent: $requested."
  expected_role=$requested
  expected_model=$resolved_model
  if [ -z "$resolved_model" ]; then
    inherit=1
    expected_effort=$requested_effort
  elif [ -n "$pinned_effort" ]; then
    if [ -n "$requested_effort" ] && [ "$requested_effort" != "$pinned_effort" ]; then
      fail "requested effort does not match the pinned effort."
    fi
    expected_effort=$pinned_effort
  else
    [ -n "$requested_effort" ] || fail "this agent requires --effort."
    expected_effort=$requested_effort
  fi
}

sessions_dir=''
requested_agent=''
requested_effort=''
expected_role=''
expected_model=''
expected_effort=''
inherit=0
thread_id=''
while [ "$#" -gt 0 ]; do
  case "$1" in
    --sessions-dir|--agent|--effort)
      [ "$#" -ge 2 ] && [ -n "$2" ] || fail "option requires a value."
      case "$2" in --*) fail "option requires an explicit value." ;; esac ;;
  esac
  case "$1" in
    --sessions-dir)
      sessions_dir=$2; shift 2 ;;
    --agent)
      [ -z "$requested_agent" ] || fail "select exactly one --agent."
      requested_agent=$2; shift 2 ;;
    --effort)
      [ -z "$requested_effort" ] || fail "select exactly one --effort."
      requested_effort=$2; shift 2 ;;
    --help|-h) usage; exit 0 ;;
    --*) fail "unknown argument." ;;
    *) [ "$#" -eq 1 ] || fail "exactly one trailing THREAD_ID is required."
       thread_id=$1; shift ;;
  esac
done
[ -n "$thread_id" ] || fail "exactly one THREAD_ID is required."

if ! printf '%s\n' "$thread_id" | LC_ALL=C grep -Eq '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'; then
  fail "THREAD_ID must be a lowercase UUID."
fi

if [ -n "$requested_effort" ] && [ -z "$requested_agent" ]; then
  fail "use --effort only with --agent."
fi
if [ -n "$requested_agent" ]; then
  resolve_agent "$requested_agent"
fi

if [ -z "$sessions_dir" ]; then
  if [ -n "${CODEX_HOME-}" ]; then
    sessions_dir=$CODEX_HOME/sessions
  else
    [ -n "${HOME-}" ] || fail "HOME is unset and CODEX_HOME was not supplied; pass --sessions-dir explicitly."
    sessions_dir=$HOME/.codex/sessions
  fi
fi

[ -d "$sessions_dir" ] || fail "sessions directory is unavailable."

tmp_base=${TMPDIR:-/tmp}
case "$tmp_base" in
  /*) ;;
  *) tmp_base=/tmp ;;
esac
matches_file=''

cleanup() {
  if [ -n "$matches_file" ] && [ -f "$matches_file" ]; then
    case "$matches_file" in
      "$tmp_base"/codex-advisor-runtime.*)
        rm -f "$matches_file"
        ;;
      *)
        printf '%s\n' "ERROR: refusing cleanup of unexpected temporary file." >&2
        ;;
    esac
  fi
}

trap cleanup 0 HUP INT TERM

matches_file=$(mktemp "$tmp_base/codex-advisor-runtime.XXXXXX") || fail "could not create a temporary match list."

# Match only the exact rollout filename suffix; do not inspect any rollout contents
# until exactly one filename has been found.
if ! find "$sessions_dir" -type f -name "rollout-*-$thread_id.jsonl" -print > "$matches_file"; then
  fail "could not enumerate rollout filenames under the sessions directory."
fi

match_count=$(awk 'END { print NR + 0 }' "$matches_file")
case "$match_count" in
  0) fail "no rollout filename matched the requested thread id." ;;
  1) ;;
  *) fail "multiple rollout filenames matched the requested thread id." ;;
esac

IFS= read -r rollout_file < "$matches_file" || fail "could not read the matched rollout filename."
[ -f "$rollout_file" ] || fail "matched rollout is unavailable."

# An entry without a pinned model runs the parent's dial: read it from the parent's
# last turn_context recorded before the child's session metadata. Timestamps compare
# as strings, which orders them only in the host's fixed millisecond UTC form.
if [ "$inherit" -eq 1 ]; then
  tab=$(printf '\t')
  stamp='^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}[.][0-9]{3}Z$'
  child_link=$(jq -r -s --arg stamp "$stamp" '
    [ .[] | select(.type == "session_meta") ] as $sessions |
    if ($sessions | length) == 1 and ($sessions[0].payload.parent_thread_id? | type) == "string"
       and ($sessions[0].timestamp? | type) == "string" and ($sessions[0].timestamp | test($stamp))
    then "\($sessions[0].payload.parent_thread_id)\t\($sessions[0].timestamp)"
    else error("missing parent linkage") end
  ' "$rollout_file" 2>/dev/null) || fail "child parent linkage or creation time is missing or unqualified."
  parent_id=${child_link%%"$tab"*}
  child_time=${child_link#*"$tab"}
  if ! printf '%s\n' "$parent_id" | LC_ALL=C grep -Eq '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'; then
    fail "child parent linkage is invalid."
  fi
  if ! find "$sessions_dir" -type f -name "rollout-*-$parent_id.jsonl" -print > "$matches_file"; then
    fail "could not enumerate rollout filenames under the sessions directory."
  fi
  [ "$(awk 'END { print NR + 0 }' "$matches_file")" -eq 1 ] || fail "the parent rollout is missing or ambiguous."
  IFS= read -r parent_file < "$matches_file" || fail "could not read the parent rollout filename."
  parent_dial=$(jq -r -s --arg before "$child_time" --arg stamp "$stamp" '
    [ .[] | select(.type == "turn_context") ] as $turns |
    if any($turns[]; (.timestamp? | type) != "string" or (.timestamp | test($stamp) | not))
    then error("unqualified parent timestamp") else . end |
    [ $turns[] | select(.timestamp <= $before) ] |
    if length == 0 then error("missing parent turn") else
      (last.payload) as $turn |
      if ($turn.model? | type) == "string" and $turn.model != "" and
         ($turn.effort? | type) == "string" and $turn.effort != ""
      then "\($turn.model)\t\($turn.effort)" else error("missing parent dial") end
    end
  ' "$parent_file" 2>/dev/null) || fail "the parent model and effort before this dispatch are missing or unqualified."
  expected_model=${parent_dial%%"$tab"*}
  [ -n "$expected_effort" ] || expected_effort=${parent_dial#*"$tab"}
fi

# The jq program reads only the matched JSONL and constructs a new allowlisted object.
# It rejects absent or conflicting required routing values instead of inferring them.
if ! jq -ce -s --arg expected_thread_id "$thread_id" --arg expected_role "$expected_role" \
  --arg expected_model "$expected_model" --arg expected_effort "$expected_effort" '
  def string_or_null:
    if type == "string" then . else null end;

  [ .[] | select(.type == "session_meta") | .payload ] as $sessions |
  [ .[] | select(.type == "turn_context") | .payload ] as $turns |
  if ($sessions | length) != 1 then
    error("missing or ambiguous session metadata")
  elif ($turns | length) == 0 then
    error("missing turn context")
  else
    $sessions[0] as $session |
    ($session.id? | string_or_null) as $session_thread_id |
    ($session.parent_thread_id? | string_or_null) as $parent_thread_id |
    ($session.agent_role? | string_or_null) as $agent_role |
    ($session.agent_path? | string_or_null) as $agent_path |
    ($session.model_provider? | string_or_null) as $model_provider |
    [ $turns[] | (.model? | string_or_null) ] as $models |
    [ $turns[] | (.effort? | string_or_null) ] as $efforts |
    [ $turns[] | ((.sandbox_policy? // {}) | .type? | string_or_null) ] as $sandbox_types |
    [ $turns[] | ((.permission_profile? // {}) | .type? | string_or_null) ] as $permission_types |
    [ $turns[] | (.cwd? | string_or_null) ] as $cwds |
    if $session_thread_id == null or $session_thread_id != $expected_thread_id then
      error("session metadata does not identify the requested thread")
    elif $agent_role == null or $agent_role == "" then
      error("missing agent role")
    elif any($models[]; . == null or . == "") then
      error("missing model")
    elif any($efforts[]; . == null or . == "") then
      error("missing effort")
    elif ($models | unique | length) != 1 then
      error("conflicting models")
    elif ($efforts | unique | length) != 1 then
      error("conflicting efforts")
    elif ($sandbox_types | unique | length) != 1 then
      error("conflicting sandbox policy types")
    elif ($permission_types | unique | length) != 1 then
      error("conflicting permission profile types")
    elif ($cwds | unique | length) != 1 then
      error("conflicting working directories")
    elif $expected_role != "" and
      (($parent_thread_id // "" | test("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$") | not) or
       any($cwds[]; . == null or . == "")) then
      error("parent or working directory evidence is missing or invalid")
    elif $expected_role != "" and
      ($agent_role != $expected_role or $models[0] != $expected_model
       or $efforts[0] != $expected_effort) then
      error("role, model, or effort does not match the requested contract")
    elif $expected_role != "" and
      (any($sandbox_types[]; . == null or . == "") or
       any($permission_types[]; . == null or . == "")) then
      error("permission evidence is missing")
    else
      {
        thread_id: $session_thread_id,
        parent_thread_id: $parent_thread_id,
        agent_role: $agent_role,
        agent_path: $agent_path,
        model_provider: $model_provider,
        model: $models[0],
        effort: $efforts[0],
        sandbox_policy_type: $sandbox_types[0],
        permission_profile_type: $permission_types[0],
        cwd: $cwds[0]
      }
    end
  end
' "$rollout_file" 2>/dev/null; then
  fail "missing, ambiguous, invalid, or conflicting routing/permission evidence, or role settings mismatch."
fi
