# Microsoft 365 Copilot agent: VSL governance spec assistant

## Set up (once)

1. Create an agent (Copilot agent builder, or Copilot Studio) named
   "VSL governance spec assistant".
2. Instructions: paste `instructions.md` from this folder. If the
   instructions field is too short for it, paste the first section and add
   the file as knowledge.
3. Knowledge: upload `vsl-governance.template.yaml` and
   `vsl-governance-reference.md`, and add the SharePoint or OneDrive folder
   where your requirements documents live.

## Use

Attach or name the requirements document and ask: "Draft the VSL governance
spec for this agent from this document, and interview me for anything
missing." Ask it to put requirement ids and Azure DevOps or Jira keys under
`references:`.

The agent drafts the spec; it cannot check or build it. Save the YAML into
the repository (a pull request runs `python -m vsl_core.spec check`), or
hand it to the developer.
