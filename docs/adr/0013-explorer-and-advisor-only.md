---
status: accepted
---

# Explorer and advisor only; the primary carries the main line

## Decision

The primary implements the main line itself. The plugin supplies two helper roles
and a few checks that code enforces. It does not guide delegation of
implementation, and it calls no other harness.

**Native entries.** Two entries remain, named by role without a tier:

- `ca_explorer` pins `gpt-6-luna` and allows `xhigh` (default) and `max`. It does
  not pin effort; the caller passes `reasoning_effort` on every spawn.
- `ca_advisor` writes neither `model` nor `model_reasoning_effort`. Under
  `fork_turns: none` the host gives the child the primary's model and effort, so
  the advisor is never weaker than the work it reviews and no model ranking is
  needed.

Both entries carry only their task contract and return format, and both start
fresh threads only. The seventeen tier-named entries and the worker role are
deleted. The installer still deletes no old filename
([ADR-0008](0008-installer-deletes-no-old-filenames.md)); the route gate rejects a
leftover old entry instead.

**Routing profile.** It keeps the Explorer's dial line, one statement that the
Advisor inherits the primary's dial, the effort ordering, and the host effort
aliases. It stays the single data source that the entry templates are tested
against. Capability tiers and their table, the basis table, the model segment
table, the unknown-model fallback, the consultation and acceptance mappings, the
declared assumptions, and the pinned-effort list are deleted.

**Route gate (`PreToolUse`).** The `Route:` line, its "immediately before the call"
rule, tiers, and bases are deleted. For a `ca_` spawn the gate reads only the
structured `spawn_agent` arguments and the parent rollout, and checks in order: the
entry exists among the shipped templates; `task_name` and `message` are nonempty;
`fork_turns` is `none`; an Explorer effort is one the entry allows; an Advisor
`model`, when given, equals the primary's model; an Advisor `reasoning_effort`,
when given, is not lower than the primary's current effort in the effort ordering.
The primary's dial is the last `turn_context` before the call. Every denial names
the valid values: current entry names, allowed efforts, `fork_turns: none`, and the
primary's current effort. Two spawns in one turn both pass, because nothing binds a
spawn to a preceding message. The `followup_task` and `send_message` matchers stay:
any continuation to a `ca_` thread is denied with an instruction to open a new
thread. The reuse window, the continuation dial check, and the 30-minute constant
are deleted. Spawns of other entries pass unchanged.

**Dispatch check (`PostToolUse`).** It reads the child's first `turn_context`. An
Explorer must run the entry's model at the dispatched effort; an Advisor must run
the primary's model at an effort not lower than the primary's. A mismatch or
missing evidence keeps the existing pending message, which now names expected and
actual values.

**Process consultation serves the interactive primary.** `SessionStart` injects no
posture when the session source is `exec` or a subagent. One posture remains: the
former reduced posture plus the adoption block; the full posture is deleted, and
posture selection no longer reads the routing profile. Entry templates carry no
posture block. The consultant runs the caller's model and effort, with effort first
normalized through the host aliases. Because the consultant always runs the caller's
model, the adoption block's model comparison is dropped: advice resting on a
reasoning flaw is rejected directly, and the reconcile call is retired. A caller
with an entry identity receives an explicit failure stating that process
consultation serves only the primary. Calls from lanes are not blocked in the
consultation server. The request-trace check is unchanged.

**Independent acceptance and finding grades.** Each Advisor finding carries
`file:line`, the trigger path, the consequence for a real user, whether its
precondition is common, and one label: `blocking`, `suggestion`, or `rare`. Before
fixing anything the primary states in one sentence what a real user meets and how
often. A finding that needs a rare configuration, an extreme concurrent timing, an
environment broken mid-run, or an unsupported platform is `rare` and is listed, not
fixed. Five narrow red lines are `blocking` regardless of frequency: authorization
or authentication bypass; leaking credentials or another user's data;
unrecoverable data loss or corruption; billing errors; and unapproved irreversible
external writes. Structure and quality remarks are `suggestion`; the primary
decides by cost and they trigger no re-review. Advisor labels are claims; the
primary's grade decides. Only `blocking` returns to rework and triggers another
round. One change gets at most two rounds; a `blocking` finding left after round
two goes to the user. When the same spot is `blocking` in two consecutive rounds,
patching stops and the primary chooses one of: delete or revert, one simplification
pass, or ask the user; the first two ask the user when they would change behaviour
the user approved. No round-state file exists. The acceptance dial is the primary's
own dial inherited by the Advisor; the build-tier acceptance mapping is deleted.

**Context budget.** `tests/test_context_budget.py` caps each shipped Markdown file,
each entry template's `developer_instructions`, and their total; a shipped Markdown
file without a registered cap fails. The caps are set after feature deletion and
before prose trimming, are written only in that test, and are never raised to fit
measured sizes afterwards. Prose keeps only judgments that evidence shows are
triggered and that code cannot enforce; a paragraph that restates what a hook
checks is deleted, and each rule lives where it acts.

**Release.** The plugin version is `0.4.0`, a breaking change for callers of the
old entry names, the `Route:` line, and Architect mode. The `0.4.0` reservation for
a grok lane is cancelled.

## What this supersedes

- [ADR-0001](0001-codex-native-dual-mode-orchestration.md) and
  [ADR-0003](0003-autonomous-primary-and-tiered-role-pool.md): Architect mode and
  the tiered role pool. ADR-0003's complete-attempt definition and fresh-thread
  policy stand.
- [ADR-0002](0002-luna-astra-implementation-routing.md): implementation routed to
  Luna or Astra.
- [ADR-0004](0004-tier-named-entries-first-round-pool.md): tier-named native entries.
- [ADR-0005](0005-acceptance-ownership-and-verification-batches.md): the part where a
  Worker entry runs delegated checks. The primary runs writing checks itself; an
  Explorer may run a check that writes nothing. Acceptance ownership, evidence
  reuse, verification batches, and check selection stand.
- [ADR-0006](0006-mainstay-crux-rescue-and-process-consultation.md): the three tiers
  and the escalation path through them; consultation by workers and Explorers;
  posture chosen by comparing the caller's and the advisor's model; the tier-based
  acceptance dial; and `0.4.0` reserved for the grok lane. The consultation
  mechanism and the dispatch verification stand.
- [ADR-0007](0007-load-orchestration-on-events.md): the skill-description events for
  Architect mode, delegating, accepting, reworking, or escalating delegated work, and
  delegate posture.
- [ADR-0011](0011-model-capability-segments.md): model capability segments.
- [ADR-0012](0012-gpt-6-2-across-the-routing-profile.md): `0.4.0` reserved for the
  grok lane, and the segment-table placements that kept replaced models ranked for
  primaries.

## Basis

Retired names, kept here so later readers can map old records: entries
`ca_explorer_mainstay_m`, `ca_explorer_mainstay_h`, `ca_explorer_crux_m`,
`ca_explorer_crux_h`, `ca_explorer_rescue`, `ca_worker_mainstay_m`,
`ca_worker_mainstay_h`, `ca_worker_crux_m`, `ca_worker_crux_h`,
`ca_worker_rescue_m`, `ca_worker_rescue_h`, `ca_advisor_mainstay_m`,
`ca_advisor_mainstay_h`, `ca_advisor_crux_m`, `ca_advisor_crux_h`,
`ca_advisor_rescue_m`, `ca_advisor_rescue_h`; tiers `mainstay`, `crux`, `rescue`;
segments `starter`, `midrange`, `premium`, `flagship`; the bases `key-difficulty`,
`failure`, `user-declaration`, `acceptance-mapping`; the full posture; the reconcile call.

The user mostly runs Codex as the execution end of two other harnesses and sometimes
directly. The role pool served neither use. Session records from `0.3.0` through
2026-12-13 on WSL and Windows show:

- In lanes, 20 of 26 worker threads ran a weaker model than the lane, 13 of them
  `gpt-6.2-astra` handing to `gpt-6.2-sol`. The model the upper harness chose did
  not do the work.
- Cross-model comparisons written in prose were miscounted: five interactive
  independent acceptances sent `gpt-6-astra` work to `gpt-6.1-sol`.
- `rescue` had no use, the `failure` basis none, and Architect mode no declaration.
  After the `Route:` gate shipped, all three non-development interactive spawn
  attempts were denied and none followed; a second parallel spawn in one turn was
  always denied.
- Skill and reference prose totalled 38,459 characters and entry
  `developer_instructions` 37,835, of which 21,670 were copies of one posture.
- Posture injected into lanes and delegates drove most consultation calls, and 13
  of the 17 commits to the scripts after `0.3.0` chased host protocol changes.

The user decided on 2026-12-13 to drop the tiers, the bases, and the `Route:` line,
to let the advisor inherit the primary's model, to pin the Explorer to
`gpt-6-luna[xhigh*, max]`, and to delete the worker ("感觉确实有些绕，先删掉worker吧，后面再看").
A reintroduced helper worker first settles its model, whether it can be continued,
whether lanes may dispatch it, and the scope of "helper".

Pre-work probes on 2026-12-13 (`.scratch/primary-first/acceptance.md` §01):

- Inheritance: `codex-cli 0.177.3` on WSL and on Windows, under `codex exec`, with
  an entry that writes no model or effort. Each child ran its own parent's dial
  (`gpt-6-luna[medium]`, `gpt-6.3-astra[low]`), not the configuration default
  `gpt-6.2-sol[high]`. The host also honoured an explicit lower effort and an
  explicit other model, which is why the gate rejects both. Interactive sessions
  were not exercised.
- Consultation: a `gpt-6.3-astra` primary consulting at its own dial returned in
  8.7 s at `medium` and 10.3 s at `high`, inside the 180-second base timeout.
- Request trace: all 32 `trace` failures since `0.3.0` were format drift (pre-`0.3.13`
  readers meeting sharded trace references on hosts `0.171.0` and `0.172.0`); none
  was a real inconsistency. Whether the check stays is the user's decision and is
  outside this record.

The budget rule follows fable-advisor ADR 0044 decision 8: caps first, then
trimming, and no raising afterwards.

## Alternatives not adopted

- Two tiers, `mainstay` and `crux`, with one escalation step: chosen first, then
  dropped the same day because a tier still needs a basis, a declaration, and a
  ranking that prose miscounts.
- A fixed Advisor model: inheritance holds on both hosts, and a fixed model
  reintroduces the ranking problem whenever the primary changes generation.
- Deleting the continuation matchers with the worker: kept, because "independent
  acceptance uses a fresh thread" is then enforced by code instead of prose, at a
  far smaller cost than the deleted window and dial checks.
- Blocking lane calls in the consultation server: not adopted while the injection
  stop has not been observed to fail.
- A per-file cap of the measured size plus a margin (fable-advisor ADR 0043
  decision 10): superseded there by ADR 0044, and it grows with every trim.
- A judgment card, a telemetry ledger, new edit, plan, or `Stop` gates, and a lane
  dispatch ban: no evidence of need.
