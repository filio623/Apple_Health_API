# Apple Shortcuts Health Exporter
*Created: 2026-03-29 16:30 EDT*
*Last Major Update: 2026-03-29 16:45 EDT*

This guide establishes the primary, zero-cost, fully-automated sync path from your iPhone to the backend database using native iOS Apple Shortcuts.

## Requirements
*   An iPhone running iOS 15+.
*   Your local Mac running the `uvicorn` backend at `http://<your-mac-ip>:8000/ingest/health`.

## Step-by-Step Configuration

1. **Open the Shortcuts App** on your iPhone.
2. Tap the `+` to create a new **App Shortcut**.
3. **Action 1: Find Health Samples**
    *   Search for "Find Health Samples".
    *   Set **Type** to `Steps`.
    *   Add Filter: `Start Date` is within the last `1 Day`.
4. **Action 2: Format Dates** (Optional but recommended)
    *   Use the "Format Date" action to ensure the output matches standard ISO8601 `YYYY-MM-DDTHH:MM:SSZ` logic.
5. **Action 3: Dictionary**
    *   Search for "Dictionary".
    *   Create a structure that matches `docs/sample_payload.json`:
        *   Create key `metrics` as an Array.
        *   Inside the Array, add a Dictionary.
        *   Keys: `type` (Text: "steps"), `value` (Variable: Magic Variable pointing to the Health Sample's Value), `start_time` (Date), `end_time` (Date), `unit` (Text).
        *   Add the `source` sub-dictionary with `name` (Apple Watch).
6. **Action 4: Get Contents of URL**
    *   Search for "Get Contents of URL".
    *   URL: Your mac local IP e.g., `http://192.168.1.15:8000/ingest/health`
    *   Method: `POST`
    *   Headers: Add any Authentication headers if you configure an API Key on the FastAPI backend later.
    *   Request Body: `JSON`
    *   Pass the output of the "Dictionary" step as your File/Dictionary.

## Automating the Sync
You can use the **Automation** tab in the Shortcuts App to trigger this batch upload automatically:
*   "When Charger is connected"
*   "Every morning at 8:00 AM"

Because the DB logic uses `sync_hash` idempotency, you can set the Shortcut to query the last 7 days infinitely without duplicating a single record!
