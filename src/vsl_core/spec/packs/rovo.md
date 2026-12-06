# Rovo agent: VSL governance spec assistant

## Set up (once)

1. In Rovo, create an agent named "VSL governance spec assistant".
2. Instructions: paste `instructions.md` from this folder. If the
   instructions field is too short for it, paste the first section and add
   the file as knowledge.
3. Knowledge: add `vsl-governance.template.yaml` and
   `vsl-governance-reference.md` from this folder (for example as pages in a
   Confluence space the agent can read), and the Jira project and Confluence
   space where your requirements live.

## Use

Open the requirements page or epic and ask: "Draft the VSL governance spec for
this agent from these requirements, and interview me for anything missing."
Rovo can read the linked Jira issues and Confluence pages you can see; ask it
to put their keys under `references:`.

The agent drafts the spec; it cannot check or build it. Save the YAML into
the repository (a pull request runs `python -m vsl_core.spec check`), or
hand it to the developer.
