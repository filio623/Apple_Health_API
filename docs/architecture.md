# Apple Health API: Architecture
Created: 2026-03-29 13:47 EDT
Last Major Update: 2026-03-29 14:07 EDT

## Goal
Build a personal, read-only API that lets AI agents analyze the user's Apple Health history safely. The system is optimized for historical analysis over days, weeks, and months rather than second-by-second live access.

## Core Constraints
- Apple Health data can only be read locally on an authorized Apple device.
- iPhone background execution is limited and cannot support a reliable always-on local REST server.
- Data freshness will be best-effort. The system should assume delayed sync is normal and expose sync metadata.
- The project is for personal use, not App Store distribution.

## Architecture Summary
The system is a scheduled-sync bridge with three layers:

1. `iPhone exporter`
Reads HealthKit data on-device and exports batches when the app is opened, when automation runs, or when iOS grants background time.

2. `ingestion backend`
Receives authenticated uploads, validates payloads, records import metadata, and upserts normalized records into persistent storage.

3. `query API`
Exposes read-only endpoints for AI agents to request history, summaries, and trend data from the stored dataset.

## Recommended Stack
- `iPhone exporter`: start with an existing exporter app if it can reliably push JSON or CSV; build a custom app only if needed
- `backend`: Python + FastAPI
- `database`: SQLite first, with a clean upgrade path to Postgres if scale or concurrency requires it
- `validation`: explicit schemas at every API boundary

## Data Flow
1. User grants Health access on iPhone.
2. Exporter reads selected metrics such as steps, weight, heart rate, calories, sleep, and workouts.
3. Exporter sends batched data to `POST /ingest/health`.
4. Backend authenticates the request, validates the payload, stores raw import metadata, and upserts normalized records.
5. AI agents query read-only endpoints such as:
   - `GET /api/v1/metrics/{metric}`
   - `GET /api/v1/workouts`
   - `GET /api/v1/summary?window=90d`
6. Responses include freshness fields such as `last_sample_at` and `last_synced_at`.

## Persistence Model
Use a real database, not a transient cache. Minimum tables:
- `import_batches`: one row per upload attempt
- `raw_payloads`: raw file or request metadata for replay/debugging
- `metric_samples`: normalized point or interval health samples
- `workouts`: workout sessions and summaries
- `sources`: source device/app metadata

Imports must be idempotent. Prefer source UUIDs for deduplication. If UUIDs are unavailable, derive a deterministic key from metric type, timestamps, value, unit, and source.

## Freshness Expectations
This system should be presented as a personal health data store, not a live Apple Health mirror. Expected freshness:
- best case: minutes
- common case: tens of minutes to hours
- fallback case: delayed until the user opens the exporter app or triggers a manual sync

For analytics over 30 to 90 days, this is usually sufficient.

## Security Principles
- Never store secrets or tokens in version control.
- Never commit real health data or unredacted screenshots.
- Require authentication on ingest endpoints.
- Keep read APIs read-only for agents.
- Validate all external payloads and reject unknown or malformed input.

## Initial Scope
Start narrow:
- steps
- active calories
- body weight
- heart rate
- sleep
- workouts

Do not block backend progress on perfect exporter automation. A manual or semi-automated export path is enough to validate the ingestion and query architecture first.
