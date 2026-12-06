# replit.md

Replit Agent reads this file for project guidance. Keep this section in it.

{contract}

## Commands (Replit can run these)

```
pip install "super-semantics-vsl[spec]>=0.5.0"
python -m vsl_core.spec check {spec_file}
{generate_cmd}
{install_cmd}
{test_cmd}
```

Order of work: check the spec (stop if it reports errors or TODOs: they are
for the spec's owners, not for you); generate; implement the rule functions;
wire every decision point; run the tests until they pass.
