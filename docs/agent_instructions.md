# Apple Health API: LLM Integration Instructions
*Created: 2026-03-29 16:55 EDT*
*Last Major Update: 2026-03-29 16:55 EDT*

## System Prompt Guidelines
When designing an AI Agent (e.g., using LangChain, OpenAI Function Calling, or Model Context Protocol) to query this server, provide it with the following core instructions to minimize token bloat and prevent hallucination.

### 1. Check Data Quality First
**Rule:** Always begin analytical operations by calling `GET /api/v1/summary`.
**Reason:** The response contains a `quality` dict (e.g., `data_gap_hours`, `is_stale`). If `is_stale` is true, the agent must inform the user that the iPhone has not sampled data recently before hallucinating health conclusions based on missing data.

### 2. Prefer Daily Aggregates
**Rule:** If asked "How were my steps this week?" do NOT call `/api/v1/metrics/steps`. You MUST call `GET /api/v1/metrics/steps/daily`.
**Reason:** The raw endpoint will return thousands of individual 5-minute sampling intervals, causing an LLM context token overflow. The `/daily` endpoint forces SQLite to do the math and returns exactly 7 arrays holding the total daily integers.

### 3. Metric Contracts
*   The only supported metrics are exactly: `steps`, `active_calories`, `body_weight`, `heart_rate`, `sleep`.
*   Averages are returned for weight/heart rate, while strict sums are returned for steps/calories.
*   **NOTE:** Due to categorizing enums, `sleep` is completely unsupported by the `/daily` rollup endpoint. You MUST use the raw `/metrics/sleep` endpoint and intersect the interval timestamps yourself using external code.

### 4. Bounding
By default, standard metrics queries pull `limit_days=30`. Pass this query parameter securely if the user asks for "last month" vs "the last 3 days".
