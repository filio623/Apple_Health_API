# Repository Guidelines
Created: 2026-03-29 13:43 EDT
Last Major Update: 2026-03-29 13:51 EDT

## Architecture & Project Goals
This project is a personal Apple Health bridge, not a public product. The target design is a two-part system:
- an iPhone-side extractor that reads HealthKit data locally and pushes it upstream
- an always-on Python backend that stores data and exposes a read-only API for AI agents

`docs/architecture.md` is the current architecture source of truth. Keep new work aligned with these constraints: Apple Health data is only accessible locally on device, the external API should remain read-only for agents, and the stable integration point is the backend service rather than the phone.

## Repository Layout
Use `src/` for core application code, `tests/` for automated coverage, `docs/` for architecture and decision records, and `assets/` only for sanitized examples or reference material. Avoid scattering standalone files at the repository root unless they are true project entry points.

## Security & Configuration Tips
Treat privacy as a hard requirement. Never commit real health data, API keys, auth secrets, or unredacted screenshots. Any sample payloads added to `docs/`, `assets/`, or `tests/` must be synthetic or scrubbed.

Validate every external boundary. For FastAPI code, prefer explicit request and response schemas. If JavaScript or TypeScript tooling is added around the API edge, keep Zod-style runtime validation or an equivalent schema layer. Do not accept unchecked request bodies, query params, or upload payloads.

## Testing & Change Discipline
Add tests with behavior changes when practical, especially around parsing, validation, sync ingestion, authentication, and metric retrieval. Keep tests close to the architecture risks: data correctness, schema enforcement, and read-only API behavior.

Keep changes scoped. Do not reformat unrelated files or introduce new conventions silently. If you add a formatter, linter, or test runner, include the command to run it in project documentation.

## Documentation Metadata Policy
Every new Markdown document should begin with:
- `Created: YYYY-MM-DD HH:MM TZ`

For any substantial revision, update or add:
- `Last Major Update: YYYY-MM-DD HH:MM TZ`

When archiving a document, move it under `docs/archive/` and add:
- `Archived: YYYY-MM-DD HH:MM TZ`

Use explicit timestamps with timezone, such as `2026-03-29 13:51 EDT`. Do not use relative dates like "today" or "yesterday". When architecture or workflow decisions change, update the affected docs in the same change.
