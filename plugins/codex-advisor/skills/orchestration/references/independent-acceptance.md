# Independent acceptance

Read this before independent acceptance and when an Advisor review returns.
Spawn `ca_advisor` through [operations.md](operations.md).

## Decide whether it is required

High-risk delivery and explicit independent-review requests each require
independent acceptance after primary checks. Risk follows consequences,
reversibility, and difficulty checking correctness, not step count, file count,
or model. Consultation, exploration, and a check run by an Explorer cannot satisfy
it.

## Send the acceptance packet

After inspecting the deliverable and completing your checks, capture the scoped
state and send this packet to a fresh `ca_advisor` thread:

~~~text
REVIEW SCOPE
<Absolute workspace, binding task contract, acceptance conditions, and high-risk
or explicit-review trigger. Identify the exact baseline and current deliverable.>

ACTUAL CHANGES
<All changed and new files, a reproducible diff command or before/after contents,
and unrelated changes to preserve. Inspect the actual complete diff, including
untracked files, before judging readiness.>

PRIMARY VERIFICATION
<Checks you own for this acceptance: executor, scope, command, exit status,
relevant output, evidence location, and unverified items.>

PERMISSIONS
<Requested isolation and the scoped state captured before review.>
~~~

## Grade the findings

Each finding carries `file:line`, its trigger path, the consequence for a real
user, whether its precondition is common, and one label. The label is a claim;
your grade decides. Before fixing anything, write one sentence per finding: what a
real user meets and how often. Then grade it:

- `rare`: it needs a rare configuration, an extreme concurrent timing, an
  environment broken mid-run, or an unsupported platform. List it; do not fix it.
- `blocking`: a real user meets it under a common precondition. These five are
  `blocking` however rare: authorization or authentication bypass; leaking
  credentials or another user's data; unrecoverable data loss or corruption;
  billing errors; unapproved irreversible external writes.
- `suggestion`: a structure or quality remark. Fix it when the cost is worth it;
  it triggers no further review.

## Rework in bounded rounds

Only `blocking` findings return to rework, and each rework round gets a new
`ca_advisor` thread. One change gets at most two rounds; a `blocking` finding left
after the second round goes to the user. When the same spot is `blocking` in two
consecutive rounds, stop patching it and choose one: delete or revert it, simplify
it in one pass, or ask the user. Ask the user before the first two when they would
change behavior the user approved.

## Check the review

Check the Advisor's dispatch evidence and fresh thread, its complete-diff
inspection, its cited findings, and the scoped state before and after. Missing
required review, unavailable required execution, absent or conflicting evidence,
or a low-confidence verdict leaves the affected acceptance pending. Give the user
a current-state handoff: objective, binding decisions, actual changes, checks,
failure evidence, and remaining work. Independent unaffected work can continue.
