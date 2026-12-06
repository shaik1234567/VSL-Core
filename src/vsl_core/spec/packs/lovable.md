# Lovable: project knowledge for a governed agent

Paste everything below the line into the project's Knowledge (project
settings). Connect the project to GitHub, and add the workflow from the
`github` pack, so the spec is checked and the generated tests run on every
push.

Lovable cannot run Python, so the generated files are produced outside it:
a developer runs, in the repository,

```
{generate_cmd}
```

and pushes. Lovable then sees them through GitHub. The gates run in a
Supabase Edge Function (Deno), never in the React app.

---

{contract}

## Where things go in this project

- `{out_dir}/` holds the generated governance files and `rules.ts`.
- Each decision point's action lives in an Edge Function under
  `supabase/functions/`, which imports `checkDecision` and `recordAction`
  from `{out_dir}/governance.generated.ts`.
- The React app calls those Edge Functions; it never imports the governance
  files.
