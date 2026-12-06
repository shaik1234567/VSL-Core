## Governance build contract (follow exactly)

This app contains an AI agent governed by `{spec_file}`, a VSL governance
spec. The spec is the source of truth for what the agent may do. Your job is
to build the app around it, not to reinterpret it.

1. **Never change the spec.** Not its rules, thresholds, examples, gates or
   decision points. If the spec looks wrong or incomplete for what you are
   asked to build, stop and say so: the people who own the spec change it.
2. **Never write gate logic.** The gates are generated from the spec into
   `{generated}` and its tests into `{generated_tests}`. Never edit, move,
   reformat or re-implement either file. If they are missing or stale, they
   are regenerated with `{generate_cmd}`, not written by hand.
3. **You write only the rule functions** in `{rules_file}`. Each one
   implements exactly the sentence in its comment, nothing more. Fail closed:
   return `false` (or a Gamma of 0) when an input is missing or unreadable.
   Never return a constant, never call a model to decide a rule, never read
   the thresholds from anywhere but the comment and the spec.
4. **Every decision point in the spec is guarded on the server.** Immediately
   before the action, in the same server-side code path that performs it:
   `checkDecision("<decision point>", input, {{ ledger, decisionId }})`
   (Python: `await governance.check_decision(...)`). Then the action. Then
   `recordAction("<decision point>", {{ ledger, decisionId }})`. There is no
   other path to the action: no admin bypass, no retry that skips the gate,
   no client-side check instead.
5. **A denial stops the action.** Catch the error only to tell the user the
   request is held for review. Never perform the action after a denial, and
   never retry it automatically.
6. **Gates never run in the browser.** Client code calls a server endpoint;
   the server runs the gates and the action.
7. **New risky actions need the spec first.** If the app needs an action that
   changes money, data, messages or permissions and the spec has no decision
   point for it, stop and ask. Do not add an ungated action.
8. **Done means the generated tests pass**: `{test_cmd}`. Never edit, skip or
   weaken a generated test, and never mock a rule function to make one pass.
   If a test fails, fix the rule function so it does what its sentence says.
9. **Record to the ledger the spec names** (`ledger.store`). Never write gate
   records by hand; `checkDecision` and `recordAction` write them.

When you finish a change, report: which decision points you wired, which
rule functions you implemented, and the test result.
