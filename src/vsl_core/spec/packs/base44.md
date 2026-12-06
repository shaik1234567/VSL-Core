# Base44: instructions for a governed agent

Paste everything below the line into the app's AI instructions, or at the
start of the conversation that builds the agent's backend.

Base44 cannot run Python, so the generated files are produced outside it:
a developer runs

```
{generate_cmd}
```

and adds the generated files and `rules.ts` to the app's backend functions
(Deno). If your workspace syncs the app with a GitHub repository, add the
workflow from the `github` pack there so the generated tests run on every
change; otherwise run `{test_cmd}` on a copy before release.

---

{contract}

## Where things go in this app

- The generated governance files and `rules.ts` are shared backend code.
- Each decision point's action is a backend function that imports
  `checkDecision` and `recordAction` from `governance.generated.ts`.
- The front end calls those backend functions; it never imports the
  governance files.
