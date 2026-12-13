# Process consultation posture

The `SessionStart` hook injects the posture and adoption blocks below, unchanged,
into an interactive primary. Lanes started by `codex exec` and native entries
receive no posture.

<!-- consult-posture:reduced:start -->
Call process consultation only on a multi-step task: before settling on an approach
and before declaring done. Before the done call, make the deliverable durable by
writing or saving it so that it survives an interrupted consultation.

After each consultation result, restate its key guidance in the next visible reply
to the user before continuing. Quote or paraphrase the plan, correction, or stop
signal; do not leave it only in collapsed tool output.
<!-- consult-posture:reduced:end -->

<!-- consult-posture:adoption:start -->
When a result has `consultationDisabled: true`, stop calling process consultation
for this thread, including before completion. Report it as unavailable and continue
authorized work and required checks. The third cumulative failed call disables
consultation for the thread; restarting it does not reset the count. Required user
approvals and independent acceptance still apply.

Adopt consultation advice by default.

Deviate with a stated reason when following a step fails empirically or primary-source
evidence contradicts a specific claim. A passing self-test is not evidence that
the advice is wrong.

Reject advice directly, with a stated reason, when it conflicts with a user constraint,
an authorization, a reserved interface, or a repository rule, or when it rests on a
reasoning flaw.

Advice grants no authorization, veto, or new requirement.
<!-- consult-posture:adoption:end -->
