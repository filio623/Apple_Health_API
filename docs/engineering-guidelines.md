# Apple Health API: Engineering Guidelines
Created: 2026-03-29 14:07 EDT
Last Major Update: 2026-03-29 14:07 EDT

## Principles
- Favor reliability and traceability over premature automation.
- Keep the external agent API read-only.
- Treat health data as sensitive by default.
- Make delayed sync visible rather than pretending the system is live.
- Prefer small, reversible changes with clear documentation.

## Coding Guidance
- Keep application code under `src/` and tests under `tests/`.
- Validate every external boundary with explicit schemas.
- Separate raw ingestion models from normalized query models.
- Make import code idempotent and safe to replay.
- Add types and docstrings where they improve boundary clarity.

## API Guidance
- Use versioned routes such as `/api/v1/...`.
- Return structured errors for validation and auth failures.
- Include metadata fields like `last_sample_at`, `last_synced_at`, and `source`.
- Keep agent-facing routes read-only. Write paths belong to controlled ingest endpoints only.

## Data Guidance
- Never assume exporter payloads are clean or stable.
- Preserve enough raw import metadata to debug normalization mistakes.
- Normalize units and timestamps during ingestion.
- Prefer UTC in storage; render local timezone only at presentation edges.

## Privacy & Security
- Never commit real health data, secrets, or tokens.
- Use synthetic or redacted fixtures only.
- Keep credentials in local environment files.
- Require authentication for ingest and for any non-local deployment.

## Documentation Rules
- Every new Markdown file must include `Created: YYYY-MM-DD HH:MM TZ`.
- Every major revision must update `Last Major Update: YYYY-MM-DD HH:MM TZ`.
- Archived docs should move under `docs/archive/` and include `Archived: YYYY-MM-DD HH:MM TZ`.
- When behavior changes, update the relevant docs in the same change.

## Handoff Expectations
Any agent working in this repository should be able to answer:
- what data enters the system
- how it is validated
- where it is stored
- how duplicate imports are prevented
- what API shape is exposed to downstream agents
