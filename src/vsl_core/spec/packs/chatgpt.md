# ChatGPT: VSL governance spec assistant

## Set up (once)

Create a custom GPT, or a Project, named "VSL governance spec assistant".
Instructions: paste `instructions.md` from this folder (or upload it as a
file if the instructions field is too short). Files: upload
`vsl-governance.template.yaml` and `vsl-governance-reference.md`.

Check your organisation's policy before uploading requirements documents.

## Use

Upload or paste the requirements and ask: "Draft the VSL governance spec for
this agent from these requirements, and interview me for anything missing."

The GPT drafts the spec; it does not check or build it. Save the YAML into
the repository (a pull request runs `python -m vsl_core.spec check`), or
hand it to the developer.
