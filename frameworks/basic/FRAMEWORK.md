# Basic Framework

The Basic framework provides the shared Codex conventions used by every
gpt-cloud framework.

## Install

Copy the contents of this directory into the root of a target project. Review
the copied files before committing them because project-specific rules may
need to override the defaults.

## Included

- `AGENTS.md`: durable repository instructions for Codex
- `.codex/`: project-scoped Codex configuration
- `.agents/skills/`: optional repository-local skills
- `scripts/`: setup, validation, and secret-check helpers
- `hooks/`: examples for mechanical policy enforcement
- `integrations/`: guidance for Skills, MCP servers, and plugins
- `templates/`: starter project documentation
- `docs/`: architecture, workflow, and prompting guidance

## Principles

1. The core framework must work without optional integrations.
2. Existing user changes must be preserved.
3. Every implementation must include proportional validation.
4. Credentials and generated artifacts must not be committed.
5. Technology-specific rules belong in a specialized framework.
