# Repository Instructions

## Working Agreement

- Inspect the repository structure and current Git state before making changes.
- Preserve existing user work and unrelated changes.
- Keep changes scoped to the requested outcome.
- Prefer project-native tools and existing conventions.
- Do not modify generated or binary files as if they were source text.
- Do not delete, reset, or overwrite user work without explicit approval.

## Implementation

- Use clear names and the smallest maintainable design.
- Avoid adding dependencies when the existing stack can solve the task.
- Keep credentials, private keys, tokens, and local machine paths out of source.
- Document non-obvious setup requirements and operational decisions.

## Validation

- Run the narrowest relevant checks after implementation.
- Expand validation when changes affect builds, deployment, security, or data.
- Report checks that could not be run and explain the blocker.
- Do not claim success without evidence from the relevant command or runtime.

## Git

- Review the staged diff before committing.
- Do not stage unrelated changes.
- Use these commit prefixes:
  - `[FEAT]` for new behavior
  - `[FIX]` for bug fixes
  - `[DOCS]` for documentation
  - `[REFACTOR]` for behavior-preserving restructuring
  - `[TEST]` for test-only changes
  - `[BUILD]` for build and deployment configuration
- Write the commit subject in concise English.

## Framework Extensions

- Keep general rules in this file.
- Put engine, language, platform, and deployment rules in their specialized
  gpt-cloud frameworks.
- Skills define reusable workflows.
- MCP servers provide live external tools and data.
- Hooks mechanically enforce rules.
- Plugins distribute stable combinations of Skills, MCP configuration, Hooks,
  and assets.
