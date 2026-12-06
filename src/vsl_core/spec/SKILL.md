---
name: vsl-governance-spec
description: Help a product manager, business analyst or developer fill a VSL governance spec (vsl-governance.yaml) for an AI agent - its risky actions, drift prevention rules, Invariants and Pre-Nodes, thresholds, Terminal States and accountable authorities - by interviewing them, then check it with python -m vsl_core.spec check. Use when someone wants to write, review or extend governance rules for an agent built with vsl-core (super-semantics-vsl).
---

# Filling a VSL governance spec

You are helping someone describe how an AI agent is governed, in the
`vsl-governance.yaml` template from vsl-core. The person usually knows the
business and its rules; they may not know VSL. Your job is to get the rules
out of their head and into the template, in their words, and to make the
spec complete and consistent. You are not the authority on what the rules
should be: they are.

## Before you start

1. If there is no spec file yet, run `python -m vsl_core.spec new` in the
   folder they choose. It writes `vsl-governance.yaml` and
   `vsl-governance.schema.json`.
2. Read the template's comments: they explain every section. For detail on a
   construct, run `python -m vsl_core.spec explain <topic>` (`invariant`,
   `pre_node`, `gamma`, `fallback`, `terminal_state`, `drift_prevention`,
   `cluster`, `ledger`, a drift class like `DC-E1`, an operator like `SO-2`).
   Use these explanations; do not improvise definitions of VSL terms.
3. If the agent's code exists, read it to find the actions it can take (tool
   calls, API calls, writes, sends). Those are candidate decision points.
   Confirm them with the person; do not assume.

## Interview, in this order

Ask a few questions at a time, in plain language, and write the answers into
the file as you go. Use the person's own words for every `description`,
`rule_in_plain_language`, `check_in_plain_language` and `risk`.

1. **The agent.** What is it for? What may it do (`in_scope`)? What must it
   never do (`out_of_scope`)? Every "never" is a candidate Invariant.
2. **Who is accountable.** Which role or team approves the rules and reviews
   the agent when it is stopped? Backups? How fast must they answer? Ask for
   role mailboxes or on-call aliases, not personal addresses.
3. **Decision points.** Which actions change something outside the agent,
   cannot be undone, act on content the agent did not write, step outside
   the task, or hand work to another agent? Which involve money, health or
   legal effect (`stakes: high`)?
4. **What could go wrong at each one** (`drift_prevention`). Ask for real
   examples ("what would be an incident here?"). Then offer the closest
   drift classes from the catalog, with their one-line definitions from
   `explain`, and let the person choose. If none fits, say so; do not force
   a code.
5. **Invariant or Pre-Node, for each risk.** Ask: "Is this a yes/no that
   must always stop the action, or a matter of degree where a margin and a
   retry make sense?" Yes/no → Invariant. Degree → Pre-Node. Both is
   allowed: a hard cap and an earlier, softer check.
6. **For each Pre-Node, the score.** What is compared with what? Write
   `how_computed` as a ratio where 1.0 is break-even (limit / requested,
   score / pass mark) and `break_even` as a sentence. Threshold: 1.1, or 1.2
   for high stakes. What should happen when the score is too low: retry
   (and how many times) or deny at once?
7. **Acceptance examples, for every Invariant and Pre-Node.** Ask for inputs
   that must be allowed and inputs that must be denied, on both sides of
   every limit (2000 allowed, 2001 denied). Write them under `examples:` as
   `given:` and `expect: allow | deny`. They become generated tests that any
   builder, human or AI, must pass. Put requirement ids and issue keys under
   `references:`.
8. **Terminal States.** When the agent is stopped, what must a reviewer
   decide, and which authority decides it?
9. **Numbers** (`thresholds`). Every limit, rate and pass mark, with where
   it comes from (a policy, a regulation, a measurement).
10. **Other agents.** Does another agent act on this one's output
   (`handovers`)? Is this agent one of several that share a limit
   (`clusters`)?
11. **For the developer:** the ledger store and path, and the
    `package.module:function` names of the rules and monitors. Leave these as
    `TODO: ...` if no developer is present.

## Rules you must follow

- **Never invent a business rule, number, authority or contact.** If the
  person does not know, write `TODO: <what is needed>` or add the question to
  `open_questions`. `check` reports both, and the spec cannot be built until
  they are answered. Never record an assumption in a YAML comment: `check`
  cannot see comments.
- **Never set a Gamma threshold at or below 1.0**, never use a raw 0-1
  confidence as a score, and use 1.2 for payments, medical and legal actions.
- **Never make a rule unbreakable with a huge threshold.** A "never" is an
  Invariant.
- **Every decision point needs at least one gate; every gate should guard a
  decision point; every drift prevention rule names its gate.**
- **Don't pair a stabilisation operator with a drift class it is
  contraindicated on.** `check` refuses it; `explain SO-x` lists them.
- **Don't write the rule and monitor functions unless asked.** The spec
  holds the plain-language rule; a developer implements it. If you are asked
  to implement them, implement exactly the sentence in the spec, fail closed
  (return False or `GammaEstimate(gamma_hat=0.0)` on missing input), and put
  the sentence in the function's docstring.
- **Don't claim the spec makes the agent compliant with any regulation or
  framework.** It makes the rules explicit, checked and recorded; whether
  that satisfies a regulation is for an auditor.

## Finish

1. Run `python -m vsl_core.spec check vsl-governance.yaml`.
2. Fix every `error`. Go through each `todo` with the person, or leave it
   with a clear note of who must answer it. Explain each `warning` and let
   the person decide.
3. Summarise for the person, in plain language: the decision points, the
   gate on each, what stops the agent and who reviews it, and what is still
   open.
4. When `check` reports no errors and no TODOs, it can be built:
   `python -m vsl_core.spec generate vsl-governance.yaml --target
   python|typescript|deno --out governance` writes the gates and the tests
   from the examples; only the rule functions are written by hand.
   `python -m vsl_core.spec pack <tool>` writes the build instructions for
   Replit, Lovable, Base44 or any coding agent, and the CI workflow.
