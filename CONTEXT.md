# Codex Advisor

Shared vocabulary for the primary's own work, its two helper roles, consultation,
and acceptance.

## Language

**Primary agent**:
The agent that owns the user's task, decomposition, technical decisions within authorization, and final acceptance. It implements the main line itself and may hand read-only evidence gathering to an **Explorer** and independent acceptance to an **Advisor**.
_Avoid_: Treating autonomy as authority to change user goals, acceptance conditions, or resource limits; Architect mode or delegating implementation to a worker (retired).

**Advisor**:
A read-only judgment role used for process consultation and independent acceptance. The primary checks its evidence, owns the decision, and explains material disagreement.
_Avoid_: Treating advice as authorization, an automatic veto, or a new binding requirement; a separate reviewer role.

**Explorer**:
A read-only evidence role that investigates scoped questions and returns precise sources, observations, examined scope, and gaps.
_Avoid_: Assigning implementation or counting exploration as independent acceptance.

**Native entry**:
A shipped Codex custom agent named by role: `ca_explorer` or `ca_advisor`. `ca_explorer` fixes its model and leaves effort to the caller; `ca_advisor` fixes neither and runs the **Primary agent**'s **Dial**.
_Avoid_: Naming an entry by model or tier; the retired tier-named entries such as `ca_explorer_mainstay_m`, `ca_worker_crux_m`, or `ca_advisor_rescue_h`.

**Routing profile**:
The authoritative source for the **Explorer**'s allowed dials, the rule that the **Advisor** inherits the primary's dial, the effort ordering, and the host effort aliases.
_Avoid_: Repeating model names, effort options, or defaults in the orchestration doctrine; a hand-edited installed copy; capability tiers (`mainstay`, `crux`, `rescue`), model segments (`starter`, `midrange`, `premium`, `flagship`), and consultation or acceptance mappings (retired).

**Companion installer**:
The plugin script that writes the shipped native entries onto `$CODEX_HOME/agents`, overwriting this plugin's own files and touching nothing else.
_Avoid_: Hand-editing installed entries; expecting the installer to preserve a hand-edited copy.

**Dial**:
A model at one reasoning effort. The **Explorer**'s allowed dials come from the **Routing profile**; the **Advisor**'s dial is the primary's current dial.
_Avoid_: Reconstructing dial values from doctrine prose; a role-and-tier cell or a model ranking (retired).

**Complete attempt**:
An executor's attempt through its assigned work and ordinary checks, ending in accepted completion, failed acceptance, or concrete inability. A consultation attempt must return an allowed result that answers the decision in context with a supportable conclusion.
_Avoid_: Counting intermediate test or tool failures, or mere disagreement with advice, as complete failed attempts.

**Process consultation**:
A zero-argument judgment call by the interactive **Primary agent** that receives its current effective context, runs at its **Dial**, and returns a plan, correction, stop signal, or explicit failure. It uses no request packet and never replaces independent acceptance.
_Avoid_: Decision packet; a caller-written summary; fabricated advice after failed context reconstruction; consultation from a lane or a native entry.

**Reduced posture**:
The only consultation posture, given to the interactive **Primary agent** at session start. On multi-step work it calls before settling on an approach and before declaring done.
_Avoid_: Injecting a posture into a lane or a native entry; the full posture or selecting a posture by model identity (retired).

**Reconcile call**:
One additional process consultation that states the evidence-advice conflict and asks which constraint breaks the tie.
_Avoid_: Silently changing direction.

**Primary checks**:
The checks the primary owns and confirms for acceptance. It runs them itself; an **Explorer** may run a check that writes nothing. The record carries executor, scope, command, exit status, output location, and unverified items. Inspecting the actual complete diff and confirming that a test can fail for the intended requirement stay with the primary.
_Avoid_: Treating a delegated run as the acceptance decision; repeating a valid result only because the executor or session changed.

**Verification batch**:
A group of acceptance checks with one named executor, formed separately from ticket and dispatch boundaries so that work sharing costly setup is checked together while the scope stays understandable and a failure stays locatable.
_Avoid_: Accumulating unverified premises that dependent work rests on; deferring ordinary debugging into the batch.

**Independent acceptance**:
A fresh-thread, packet-based review of the actual deliverable by the **Advisor** at the primary's **Dial**, after primary checks, required for high-risk work or an explicit review request. Each finding is graded `blocking`, `suggestion`, or `rare`; only `blocking` returns to rework, for at most two rounds per change.
_Avoid_: Reusing process consultation, a delegated check run, or an earlier review thread after corrections; treating the Advisor's grade as final; an advisor dial chosen from a build tier, or the escalation ladder (retired).

**Current-state handoff**:
A transfer of the objective, binding decisions, actual changes, checks, failure evidence, and remaining work when the primary stops and returns work to the user or to a fresh session.
_Avoid_: Replacing actual state with a copied full conversation or discarding useful partial changes.
