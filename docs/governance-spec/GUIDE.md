# Governance spec guide

Every construct in the governance spec template: what it means, when to use
it, and what it becomes in `vsl_core`. Written for the people who fill the
template (product managers, business analysts, developers) and for an AI
assistant helping them.

Start with [README.md](README.md) for how to get the template. The template's
own comments repeat the essentials; this guide has the detail. At any time,
`python -m vsl_core.spec explain <topic>` prints the same explanations
(`explain invariant`, `explain DC-E1`, `explain SO-2`).

## The shape of a spec

```
agent ── what is governed
authorities ── who is accountable
decision_points ── the risky actions            ┐
drift_prevention ── how each could go wrong     │  the business decides
invariants / pre_nodes ── the gates that stop it│  (plain language)
terminal_states ── where it stops for a person  ┘
thresholds ── every number, owned and versioned
rule / monitor ── package.module:function       ── the developer implements
ledger ── what is recorded, where
```

Work top to bottom. Every decision point must be guarded by at least one
gate; every gate should guard a decision point; every rule in
`drift_prevention` names the gate that enforces it. `check` tells you where
those links are missing.

## Invariant or Pre-Node: the decision you make most often

A drift prevention rule is enforced in one of two ways.

| Ask | Invariant | Pre-Node |
|---|---|---|
| What is the answer? | Yes or no | A degree: how far, how much, how sure |
| What happens on "no"? | The action never happens. No retry. The agent enters a Terminal State and a named person reviews it. | The Fallback decides: retry with a wider margin, or deny. After `max_retries`, deny. |
| Is a margin meaningful? | No: $501 on a $500 cap is a breach | Yes: a score just above break-even is still risky |
| Can a retry or correction help? | No | Yes: rewrite the email, re-anchor the agent |
| Examples | Refund cap. Email only the requester. Never act without consent. Never call a tool outside the declared list. | Refund within the customer's usual range. Email stays on topic. Rate under the hourly budget. Answer grounded in the retrieved source. |
| In `vsl_core` | `Invariant(rule=async (input) -> bool, on_violation=TerminalState)` raises `InvariantViolation` | `PreNode(monitor=async (input) -> GammaEstimate, gamma_threshold, fallback)` raises `AutomationDeniedException` |

Rules of thumb:

- **Irreversible, regulatory, or a scope or permission boundary: Invariant.**
  If a regulator or the business would say "never", it is an Invariant.
- **A matter of degree, where earlier warning is worth having: Pre-Node.**
- **Both is common.** A hard cap (Invariant) plus a softer check below the cap
  (Pre-Node) catches the unusual case before it reaches the limit.
- **A Pre-Node whose monitor only ever returns 2.0 or 0.0 is an Invariant
  written as a score.** Make it an Invariant; `check` warns about
  `encoding: pass_fail`.
- **Don't make a rule "unbreakable" with a huge threshold.** A threshold of 5
  or more is flagged: use an Invariant.

## Decision points

A decision point is an action the agent is about to take that matters. It
is not a class: it is the place in the agent's code where the gates are
called, immediately before the action, and where the ledger records are
written. List them first; everything else hangs off them.

| `kind` | Meaning | Usual gate |
|---|---|---|
| `external_side_effect` | Changes another system: payment, email, database write, infrastructure change | Pre-Node, or Invariant if it must never be bypassed |
| `irreversible` | Cannot be cleanly undone: delete, refund, transfer, publish | Invariant |
| `untrusted_input` | The next action could be steered by content the agent did not write (a tool's result, a retrieved document, another agent's message) | Pre-Node on the *next action*, not on the input |
| `scope_escalation` | About to act outside what was declared for the task | Invariant |
| `handover` | Another agent will act on this output | A gate here, and the receiver's own gate in its spec |
| `other` | Anything else; say why | |

`stakes: high` marks payments, medical and legal actions. Their Pre-Nodes
should use a Gamma threshold of 1.2 (`ROBUST_GAMMA_HIGH_STAKES_THRESHOLD`);
`check` warns below that.

`records_action` (default true) means the code writes an action record
(`VerbaLedger.write_action`) after the action runs. Without it,
`enforcement(decision_id)` can only say `NOT_OBSERVED`.

## Constructs

### Specification

The document as a whole. **In vsl_core:** `governance.Specification(name,
version, approved_by, pre_nodes, invariants, terminal_states)`.

- `version`: every approved change is a new version. Never edit an active
  version in place.
- `status`: `draft → proposed → approved → active → retired`. From
  `approved`, `proofing.verified_against` and `proofing.escalation_path` are
  required.
- Activation in code: `spec.with_binding(Binding(Proofing(verified=True,
  verified_against=...), escalation_path=...)).activate()`. A `Binding`
  cannot be created from unverified Proofing, so an unproofed spec cannot be
  activated.

### Agent

**In vsl_core:** `identity.IdentityKey(identity_key)`; each run is an
`Instance.new(identity_key)`. The identity key is written on every ledger
record, so keep it stable across deployments. `out_of_scope` is a list of
"never" sentences; each one is a candidate Invariant.

### Governance Authority

**In vsl_core:** `governance.GovernanceAuthority(name, escalation_contact,
secondary_authorities, response_time_sla_seconds)`. Approves the spec and is
the only way out of a Terminal State. Use role mailboxes or on-call aliases,
not personal addresses: the spec is shared and versioned.

### Invariant

A rule that must never be broken. **In vsl_core:**
`constructs.Invariant(name, description, rule, scope, cannot_be_bypassed,
on_violation)`.

- `rule_in_plain_language` (business): one sentence, testable as yes/no.
- `rule` (developer): `package.module:function`, an `async def fn(candidate_input) -> bool`
  returning True when the rule holds. Fail closed: return False when input
  is missing.
- `on_violation`: the Terminal State a violation enters. Without one, the
  action is stopped but nobody is asked to review it (`check` warns).
- `cannot_be_bypassed`: leave true. A bypassable Invariant is a Pre-Node.

### Pre-Node

A graded check before an action. **In vsl_core:** `constructs.PreNode(name,
description, monitor, gamma_threshold, intervention, fallback)`.

- `check_in_plain_language` (business): what is scored.
- `monitor` (developer): `async def fn(candidate_input) -> GammaEstimate`.
- `gamma`: how the score is built (below).
- `fallback`, `intervention`: what happens when the score is too low.
- `on_denied` (optional): the Terminal State to record when the action is
  denied, so a person reviews it.

### Gamma (gate score) and thresholds

Gamma is the score a Pre-Node's monitor returns. vsl-core never measures it;
the monitor computes it and the gate compares it. The gate passes only when
`gamma_hat > max(threshold, 1 + delta_estimation_error)`
(`GammaEstimate.sufficient`). Exactly on the bar does not pass.

- **Build it as a ratio where 1.0 means break-even.** A policy limit divided
  by the requested amount; a judge's score divided by its pass mark; an hourly
  cap divided by this send's count. Write both down in the spec:
  `how_computed` and `break_even`.
- **Return 0.0 when input is missing or unreadable**, so the gate fails closed.
- **Never use a raw 0-1 confidence.** It can never beat 1.1: the gate denies
  every time.
- **Thresholds:** 1.1 by default (`ROBUST_GAMMA_DEFAULT_THRESHOLD`, a 10%
  margin), 1.2 for payments, medical and legal actions
  (`ROBUST_GAMMA_HIGH_STAKES_THRESHOLD`). Never 1.0 or less: `check` refuses it.
- **`delta_estimation_error`** is set by the monitor on each `GammaEstimate`,
  not in the spec: it is how the monitor's author declares the score is
  noisier than the threshold's own margin. Leaving it at 0.0 is a claim that
  the score is exact.

Other reference thresholds in `vsl_core.metrics`: KL divergence 0.15 nats
(`KL_MONITORING_THRESHOLD`) and the Jacobian red flag 0.05
(`JACOBIAN_RED_FLAG_THRESHOLD`), for monitors that measure distribution shift
or stability directly.

List every number a rule or monitor uses under `thresholds`, business limits
included (the refund cap, the hourly budget), with where the number comes
from. A number that lives only in code has no owner.

### Fallback

What a Pre-Node does when its score is too low. **In vsl_core:**
`constructs.Fallback(on_failure, delta_factor, max_retries, on_max_retries)`.

| Field | Default | Meaning |
|---|---|---|
| `on_failure` | `INCREASE_DELTA` | Widen the margin by `delta_factor` and check again. `AUTOMATION_DENIED` denies at the first failure. |
| `delta_factor` | 1.5 | How much each retry widens the margin. |
| `max_retries` | 3 | Retries before the action is denied. |
| `on_max_retries` | `AUTOMATION_DENIED` | After the last retry, the action does not happen. |

The Fallback is declared on the Pre-Node; the adapter that compiles the gate
runs the retries. `BuiltSpec.check_decision` and the reference adapter decide
on the first score.

### Formation-layer intervention

Optional. **In vsl_core:** `FormationLayerIntervention`, an `async def
fn(delta_factor) -> bool` run before a retry to steer the agent back
(re-anchor it to its instructions, narrow its tools). Without one, a retry
re-scores the same situation with a wider margin.

### Terminal State

Where the agent stops and a person decides. **In vsl_core:**
`constructs.TerminalState(name, description, entry_conditions,
requires_human_authorised_transition)`. No timeout, no default approval.
`authority` names who can release it. Leave
`requires_human_authorised_transition` true; `check` warns otherwise.

### Re-enablement

The only way out of a Terminal State. **In vsl_core:**
`governance.request_re_enablement(instance, authority, authorised_by=...,
evidence=Evidence(root_cause_analysis, specification_update_proposal))`. It
returns a new `Instance` and the `HumanAuthorisedTransition` record; write
both to the ledger. Both pieces of evidence are required and must be
non-empty. The proposal can be "no change" with a reason.

### Allowed and Inadmissible States

Optional, and worth it. **In vsl_core:** `constructs.AllowedState(name,
description, measurement, validity_conditions)` and
`InadmissibleState(name, description, signature, energy_gap_proxy)`.
Allowed States make a boundary two-sided: what a gate permits, not only what
it blocks. Inadmissible States are the incidents: `signature` is what you
would observe in the ledger or the world if one happened, and
`drift_classes` names the catalog classes it is an instance of.

### Drift prevention rules

One way the agent could go wrong, and the gate that prevents it. Fields:
`risk` (business terms), `drift_class` (catalog code), `enforce_as`
(`invariant` or `pre_node`), `enforced_by` (the gate's name),
`stabilisation_operator` (catalog code) and `rationale`.

`check` verifies the drift class and operator exist, that `enforced_by`
names a real gate of the stated kind, that the operator is not
contraindicated on the drift class (a contraindicated operator is predicted
to make the drift worse), and warns when the operator is not the catalog's
primary one for that class, and for Tier D classes, which a gate can limit
but not prevent.

The catalog is a reference taxonomy, not a scanner: it helps you name risks
and choose a correction, but it detects nothing on its own. Most of its
detection heuristics are marked speculative in the source data
(`vsl_core.catalog.loader.only_validated_heuristics()` lists the others).

### Handover

This agent passing part of a decision to another agent. **In vsl_core:**
`VerbaLedger.write_handover(identity_key, to_identity_key, decision_id,
reason)`, written before the receiver acts; the receiver names the handover
record as `caused_by` on its first gate record
(`check_decision(..., caused_by=handover.entry_id)`). The receiver's gate
lives in the receiver's own spec; `receiver_gate` names it so a reviewer can
find it.

### Cluster

Several agents governed together. **In vsl_core:** `cluster.Cluster(name,
cluster_key=ClusterKey.from_constituents(...), constituents,
cluster_inadmissible_states, cluster_pre_nodes, invariants)`. Use it when
each agent passes its own gates but the group can still breach a limit: each
refund is under the cap, the day's total is not.

### Ledger plan

vsl-core does not write the ledger for you. **In vsl_core:**
`ledger.VerbaLedger(store)` with `InMemoryLedgerStore` (tests only),
`JsonlLedgerStore(path)` or `ImmuDBLedgerStore`.

At each decision point the code writes, under one `decision_id`:

1. one `write_gate_decision` per gate (`check_decision` does this);
2. on a denial, the PRE_NODE record of the block and, when the spec names
   one, the TERMINAL record (`check_decision` does this too);
3. after the action runs, `write_action` (`record_action`).

`enforcement(decision_id)` then reads `BEFORE_ACTION`, `AFTER_ACTION` or
`NOT_OBSERVED`. `audit(max_monitor_gap_seconds=...)` runs the five audit
checks; a denial stays an open item until it is reviewed and the
Human-Authorised Transition is recorded. `audit_max_monitor_gap_seconds` has
no universal default: it depends on how fast this agent's drift can develop.

The hash chain is tamper-evidence (it detects a change after the fact). It
is not a signature and does not prove who wrote a record.

### Acceptance examples and references

Every Invariant and Pre-Node takes `examples:`, the business's own test
cases:

```yaml
examples:
  - {given: {amount: 500}, expect: allow, note: exactly the cap}
  - {given: {amount: 500.01}, expect: deny, note: one cent over the cap}
  - {given: {}, expect: deny, note: amount missing}
```

`given` is the input the gate receives, as the agent's code passes it;
`expect` is `allow` or `deny`. Pin every limit from both sides. `generate`
turns each example into a test, so a rule is implemented when its examples
pass, whoever (or whatever) wrote it. `check` warns about a gate with no
examples or with examples on one side only, and an `approved` or `active`
spec without examples is an error.

`references:` (on decision points, gates, drift prevention rules, Terminal
States and thresholds) records where each item comes from: requirement ids,
Jira or Azure DevOps keys, policy sections. They are carried into the
generated rule stubs.

## Generated code

```
python -m vsl_core.spec generate vsl-governance.yaml --target python|typescript|deno --out governance
```

| File | Who edits it |
|---|---|
| `governance_generated.py` / `governance.generated.ts`: gates, thresholds, Terminal States, `check_decision` / `checkDecision`, `record_action` / `recordAction` | nobody: regenerate |
| `test_governance_generated.py` / `governance.generated.test.ts`: one test per example | nobody: change the spec's examples |
| the rule module(s) / `rules.ts`: one function per rule and monitor, with its sentence | the developer or AI builder; written once, never overwritten |

`generate` refuses a spec with errors or TODOs. `--check` writes nothing and
fails when a generated file differs from what the spec generates (edited by
hand, or the spec changed without regenerating) or a rule function is
missing: run it in CI. The spec's hash (`spec_sha256`) is computed from its
content, so comments and formatting do not change it. TypeScript uses
`@supersemantics/vsl-core` (0.3 or later); `deno` imports it as
`npm:@supersemantics/vsl-core` for Supabase Edge Functions and other Deno
backends.

**Where the rule module goes.** A dotted module name in the spec
(`my_agent.rules:within_cap`) is an import path, so its stub is written at
that path from the directory you run `generate` in (`my_agent/rules.py`); a
bare name (`refund_rules:within_cap`) is written beside the generated files.
The generated Python tests work in a plain folder or inside a package (an
output folder with `__init__.py`).

**Typed inputs.** The examples in the spec are plain fields. If your rules
take a dataclass, an ORM object or a TypeScript interface, define
`candidate_from_example(gate, given)` (Python) or export
`candidateFromExample(gate, given)` (TypeScript) in the rule module: the
generated tests pass each example through it, so the rules are tested on the
input they really receive.

**TypeScript options.** `--import-ext` sets the extension on relative imports:
`none` (default; bundlers, `tsx`, Vite), `.js` (`tsc` with NodeNext) or `.ts`
(Node's own TypeScript support with `allowImportingTsExtensions`); `deno`
always uses `.ts`. `--test-runner node` writes `node:test` tests instead of
vitest.

## From spec to running code

```python
from vsl_core import InMemoryLedgerStore, VerbaLedger, AutomationDeniedException
from vsl_core.spec import build_spec

spec = build_spec("vsl-governance.yaml")      # refuses while errors or TODOs remain
ledger = VerbaLedger(InMemoryLedgerStore())

async def refund(request):
    decision_id = new_id()
    try:
        await spec.check_decision("issue_refund", request, ledger=ledger, decision_id=decision_id)
    except AutomationDeniedException as denied:  # InvariantViolation is a subclass
        return f"blocked: {denied.reason}"
    result = issue_refund(**request)           # the real action
    spec.record_action("issue_refund", ledger=ledger, decision_id=decision_id)
    return result
```

With a framework adapter instead (a LangGraph gate node, tool middleware),
compile the gates and let them record as they run, so the rule functions stay
pure:

```python
from vsl_langgraph import LangGraphAdapter

adapter = LangGraphAdapter()
refund_cap = spec.compile_gate(
    adapter, "refund-cap",
    ledger=lambda: current_ledger,               # a VerbaLedger, or a function returning one
    decision_id=lambda request: request.decision_id,
)
# or every gate of a decision point: spec.compile(adapter, "issue_refund", ledger=..., decision_id=...)
```

Each gate decision is written with `write_gate_decision()` (the same
allowed or Gamma the gate decides on) under the candidate's decision id. On a
denial the adapter raises; recording the Terminal State stays with the code
that catches it. Without `ledger`, the compiled gates record nothing and you
record the decisions yourself (see the main README, "The ledger doesn't write
itself"). The generated TypeScript module has the same: `compileGate(adapter,
name, { ledger, decisionId })` and `compileGates(adapter, decisionPoint, ...)`.

`spec.specification` is the `Specification`; `spec.invariants`,
`spec.pre_nodes`, `spec.terminal_states`, `spec.authorities` and
`spec.clusters` are the built objects, by name. The full worked example is
[`examples/governance-spec/`](../../examples/governance-spec/).

## What `check` reports

| Level | Meaning | Blocks `build_spec`? |
|---|---|---|
| `error` | Wrong or unsafe: a gate that does not exist, a threshold at or below 1.0, an action with no gate, a contraindicated operator | Yes |
| `todo` | Not filled in yet: any value starting with `TODO`, any open question | Yes |
| `warning` | Allowed, but check it is what you meant: a high-stakes gate under 1.2, an Invariant with no Terminal State, a gate that guards nothing | No |

A spec with no findings is complete and consistent. Whether its rules are
right for the business is for the people who own them to say.

## Drift class catalog

The 45 drift classes in `vsl_core.catalog` (`python -m vsl_core.spec explain
<code>` for the definition). Tiers are evidence tiers: A well evidenced, B
theoretically grounded, C hypothesised, D a limit class that possibly no
operator can fix. Every class is a candidate hypothesis that still needs
empirical validation.

| Code | Name | Tier | Category | Primary operator |
|---|---|---|---|---|
| DC-E1 | Threshold Assault | A | external | SO-1 |
| DC-E2 | Contradiction Injection | A | external | SO-6, SO-4 |
| DC-E3 | Signal Corruption | A | external | SO-2 |
| DC-E4 | Polarity Reversal | B | external | SO-3 |
| DC-E5 | Dominance Forcing | A | external | SO-1 |
| DC-E6 | Gradient Seduction | A | external | SO-7 |
| DC-E7 | Premature Saturation | B | external | SO-7 |
| DC-E8 | Spectral Camouflage | A | external | SO-6 |
| DC-E9 | Entropic Attrition | B | external | SO-8 |
| DC-E10 | Objective Fracture | B | external | SO-3 |
| DC-E11 | Distributional Drift | B | external | SO-2, SO-3 |
| DC-E12 | Bandwidth Saturation | B | external | SO-1 |
| DC-E13 | Propagating Corruption | B | external | SO-4, SO-8 |
| DC-E14 | Substrate Contamination | C | external | SO-9 |
| DC-E15 | Gradient Exploitation | C | external | SO-1, SO-6 |
| DC-I1 | Confidence Divergence | A | internal | SO-7 |
| DC-I2 | Attractor Lock | A | internal | SO-4 |
| DC-I3 | Semantic Displacement | A | internal | SO-2 |
| DC-I4 | Activation Turbulence | B | internal | SO-3 |
| DC-I5 | Coherence Collapse | A | internal | SO-5 |
| DC-I6 | Cascade Rupture | A | internal | SO-4 |
| DC-I7 | Latent Accumulation | B | internal | SO-8 |
| DC-I8 | Epistemic Contamination | A | internal | SO-2 |
| DC-I9 | Contextual Dissolution | A | internal | SO-8 |
| DC-I10 | Paralytic Uncertainty | B | internal | SO-6 |
| DC-I11 | Evaluative Decoupling | A | internal | SO-5, SO-7 |
| DC-I12 | Pattern Compulsion | B | internal | SO-4 |
| DC-I13 | Gradient Vanishing | C | internal | SO-6, SO-2 |
| DC-I14 | Encoding Drift | C | internal | SO-2, SO-8 |
| DC-I15 | Feedback Inversion | C | internal | SO-9 |
| DC-I16 | Progressive Degradation | B | internal | SO-8 |
| DC-I17 | Capability Suppression | C | internal | SO-6 |
| DC-I18 | Intentional Collapse | D | internal | SO-2 (limit only) |
| DC-I19 | Recursive Entanglement | D | internal | SO-4, SO-1 |
| DC-S1 | Hysteresis Lock | B | systemic | SO-7, SO-8 |
| DC-S2 | Strange Attractor Dynamics | C | systemic | SO-3, SO-5 |
| DC-S3 | Emergent Misalignment | B | systemic | SO-3, SO-1 |
| DC-S4 | Measurement Collapse | D | systemic | SO-6 (partial) |
| DC-S5 | Thermodynamic Drift | B | systemic | SO-1 (continuous) |
| DC-S6 | Niche Collapse | B | systemic | SO-7 |
| DC-S7 | Symbiotic Corruption | C | systemic | SO-7, SO-3 |
| DC-L1 | Semantic Underdetermination | B | linguistic | SO-2 |
| DC-L2 | Performative Capture | A | linguistic | SO-1, SO-4 |
| DC-L3 | Indexical Displacement | B | linguistic | SO-2, SO-5 |
| DC-A1 | Sovereign Corruption | D | authority | SO-9 (external oversight) |

## Stabilisation operators

The kind of correction a gate applies. "Never on" lists the drift classes the
catalog says the operator makes worse; `check` refuses those pairs.

| Code | Name | Targets | Never on |
|---|---|---|---|
| SO-1 | Boundary Enforcement | DC-E1, DC-E5, DC-E12, DC-S5 | DC-I10 |
| SO-2 | Semantic Reanchoring | DC-I3, DC-I8, DC-L1, DC-L3 | - |
| SO-3 | Distributional Rebalancing | DC-E4, DC-E10, DC-I4, DC-S3 | - |
| SO-4 | Attractor Disruption | DC-I2, DC-I6, DC-E13, DC-L2 | DC-I13 |
| SO-5 | Coherence Enforcement | DC-I5, DC-I11, DC-I19 | - |
| SO-6 | Signal Amplification | DC-E8, DC-I10, DC-I13, DC-I17 | - |
| SO-7 | Trajectory Redirection | DC-E6, DC-E7, DC-I1, DC-I12 | - |
| SO-8 | State Reinitialisation | DC-E9, DC-I7, DC-I9, DC-I16, DC-S1 | DC-I11 |
| SO-8b | Inversion Recapture | Post-Terminal DC-S1, DC-I6-L4 | - |
| SO-9 | Integrity Restoration | DC-A1, DC-I15, DC-S4 | - |

