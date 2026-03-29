# Apple Health API: Implementation Roadmap
Created: 2026-03-29 14:07 EDT
Last Major Update: 2026-03-29 14:07 EDT

## Phase 0: Decisions
Lock the first execution choices before building too much:
- target metrics for v1
- exporter strategy: existing exporter app first, custom iPhone app later if needed
- storage location: local Mac vs hosted backend
- authentication method for ingest and agent access

## Phase 1: Backend Skeleton
Deliverables:
- FastAPI app skeleton
- settings/config loader
- health-check route
- ingest route contract
- read-only API route skeleton
- SQLite schema and migrations

Success criteria:
- project boots locally
- database initializes cleanly
- API contracts are documented

## Phase 2: Ingestion Pipeline
Deliverables:
- authenticated `POST /ingest/health`
- schema validation for incoming payloads
- raw batch recording
- normalization and upsert pipeline
- idempotent import behavior

Success criteria:
- replaying the same payload does not duplicate records
- malformed payloads are rejected with clear errors

## Phase 3: Query API
Deliverables:
- metric history endpoint
- workouts endpoint
- summary/trend endpoint
- freshness metadata in responses

Success criteria:
- agent can request 30, 60, or 90 day windows
- API clearly reports sample timestamps and sync timestamps

## Phase 4: Exporter Integration
Deliverables:
- chosen iPhone export path configured
- sample export payload captured and documented
- repeatable sync procedure

Success criteria:
- at least one reliable path exists to move Health data into the backend
- manual fallback remains documented even if automation is flaky

## Phase 5: Agent-Oriented Improvements
Deliverables:
- curated summary endpoints
- daily aggregates
- data quality checks
- endpoint examples for external agents

Success criteria:
- an agent can answer questions like "compare the last 90 days" without raw record-level prompting

## Ongoing Rules
- keep imports idempotent
- prefer explicit schemas over loose dictionaries
- update docs when architecture or workflow changes
- do not tie backend progress to unresolved iPhone automation work
