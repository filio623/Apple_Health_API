# Apple Health API: Exporter Strategy
Created: 2026-03-29 14:07 EDT
Last Major Update: 2026-03-29 14:07 EDT

## Objective
Choose the simplest iPhone-side method that can move Apple Health data into the backend consistently enough for historical analysis.

## Option 1: Existing Exporter App
Recommended starting point.

Pros:
- fastest path to real payloads
- no iOS code required up front
- useful for validating backend ingestion and schema design

Risks:
- automation may be inconsistent
- export shape is controlled by the app
- long-term reliability depends on a third-party tool

Use this when:
- the app can export JSON or CSV
- at least manual sync works consistently
- the project needs data flowing before custom iOS work

## Option 2: Custom React Native Exporter
Recommended only if the third-party path is too limited.

Pros:
- stays in JavaScript
- full control over payload shape and sync behavior
- easier integration with the backend contract

Risks:
- still requires Xcode, provisioning, entitlements, and native HealthKit setup
- background behavior is still constrained by iOS
- more moving parts than the exporter-app approach

Use this when:
- payload control matters
- you need a dedicated "sync now" UI
- the third-party exporter cannot reliably target your backend

## Option 3: Custom Swift Exporter
Strong fallback if native control becomes necessary.

Pros:
- closest to the platform APIs
- potentially simpler native integration for HealthKit and background behavior
- fewer abstraction layers than React Native

Risks:
- steepest learning curve for this project
- slower to prototype if the goal is only historical sync

Use this when:
- React Native becomes the source of complexity
- long-term reliability matters more than short-term familiarity

## Recommendation
Start with Option 1 to validate ingest, schema, and analytics. Keep the backend contract stable so it can accept data from any exporter. Move to a custom app only after a real limitation is confirmed.

## Non-Negotiables
- exporter must support the target metrics for v1
- backend ingest must be idempotent
- manual sync must remain available even if automated sync is flaky
- the system must record when data was sampled and when it was synced
