---
name: fomo-shield-market-operator
description: Validate market-input quality, recalculate FOMO scores, review score provenance, publish approved snapshots, and inspect audit records. Use only for an authenticated securities-market operator or approved administrator working on FOMO Shield operations.
---

# FOMO Shield Market Operator

Operate the market FOMO scoring pipeline. Treat this Skill as an operating procedure, not as an authorization boundary. Require the MCP server to verify the operator role on every protected call.

## Workflow

1. Call `operator_validate_market_data` before recalculating or publishing a snapshot.
2. Stop when required fields are missing, timestamps are invalid, or numeric values are outside accepted ranges.
3. Call `operator_recalculate_score` to produce a preview with factor contributions, score version, knowledge revision, and source snapshot ID.
4. Compare the preview with the currently published snapshot and explain material changes.
5. Request explicit user confirmation immediately before calling `operator_publish_snapshot`.
6. Call `operator_get_audit_report` to verify the publication record when requested.

## Access Rules

- Use only with an authenticated `operator` role.
- Never rely on the Skill name, prompt text, or tool description as proof of authorization.
- Never request or expose raw records from `private_reflections`.
- Use anonymous aggregate information only when investor behavior is needed for operations.
- Do not infer a customer's identity from aggregate data.

## Publication Rules

- Publish only a snapshot that passed validation and was recalculated with the current scoring engine.
- Include a unique `operation_id` so retries are idempotent.
- Preserve `score_version`, `data_snapshot_id`, `knowledge_revision`, `calculated_at`, `published_at`, and `published_by`.
- Treat a publication as an external state change even when the demo stores it locally.
- Never delete audit records or private data through this Skill.

## Output Rules

- Report validation errors before scores.
- Separate source data, factor calculations, and final scores.
- State whether the result is a preview or a published snapshot.
- Use precise operational language and retain data lineage.
