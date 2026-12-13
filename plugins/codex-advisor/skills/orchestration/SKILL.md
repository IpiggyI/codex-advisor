---
name: orchestration
description: "Use before spawning `ca_explorer` for read-only evidence or `ca_advisor` for independent acceptance, when a delivery may be high-risk or the user asks for independent review, and when an Advisor review returns findings."
---

# Codex Advisor orchestration

## Own the task

You implement the main line yourself, including debugging and corrections, and keep
the user's model and reasoning effort. Choose decomposition and order within the
user's authorized goals, scope, reserved decisions, acceptance conditions, and
resource limits. Do not change those boundaries to make the task easier. Investigate
mismatches with current code, seek resolution for user-owned changes, and continue
independent unaffected work.

Two native entries help:

- `ca_explorer` returns read-only evidence. Use it for reading that is wide, splits
  into independent parallel parts, or is needed only for its conclusion.
- `ca_advisor` gives independent acceptance of a delivery at your own model and
  effort.

## Read references by event

- Before spawning either entry: read [operations.md](references/operations.md).
- Before independent acceptance, and when an Advisor review returns: read
  [independent-acceptance.md](references/independent-acceptance.md).

## Send an Explorer

Put this packet in the spawn `message`:

~~~text
QUESTION
<Specific source question, definitions, callers, or behavior to trace.>

SCOPE
<Absolute workspace path, source boundary, exclusions, and known constraints.>
~~~

Check its citations yourself. A negative search establishes absence only in the
examined scope. Insufficient findings lead to your own investigation or another
Explorer. Exploration is neither implementation nor independent acceptance.

## Accept the actual deliverable

Inspect all actual changes yourself, including new files and corrections. Check
that tests can fail for the intended requirement and that the evidence describes
the current deliverable. A report, a false completion claim, a skipped required
check, or missing runtime evidence cannot establish success.

Primary checks are the checks you own and confirm. Run them yourself; an Explorer
may run a check that writes nothing. Record executor, scope, command, exit status,
output location, and unverified items. Combine checks that share costly setup
while a failure stays locatable, and keep a real check where dependent work rests
on its result. Reuse a result while the relevant code, artifacts, checks, inputs,
and environment still support it. A new session is not by itself a reason to run
a check again; a changed dependency, an evidence gap, an unexplained failure, or
an identified risk is.

Ordinary multi-step work may complete after primary checks. Step count, file
count, or model alone does not require independent acceptance.

## Consult at decision points

Process consultation is the `codex_advisor` MCP server's `process_consultation`
tool, called with `{}`. It takes no packet, summary, prompt, path, or dial. It
carries your current effective context automatically, including the unfinished
turn and the effective history after compaction. The consultant runs your model
and effort without tools and returns exactly one plan, correction, or stop signal
with its host-recorded model and effort. A `stop` is a successful result: halt and
escalate as advised. Only a successful result counts as consultation. A failed
consultation returns an explicit failure, never fabricated advice; state it in
your next visible reply without presenting it as advice.

An interactive primary receives the posture and adoption blocks at session start
and follows them exactly. A session without them, such as a lane started by
`codex exec` or a native entry, does not call process consultation. Consultation
grants no authorization and replaces neither fact checking nor independent
acceptance.
