# CareerPilot MCP — API Documentation

Base URL: `http://127.0.0.1:8003`. Interactive docs: `/docs`. Errors use `{"detail": "..."}`.

## Health

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/health` | Status plus `ai_configured`, `tavily_configured`, `jsearch_configured`. |

## MCP

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/mcp/status` | `configured`, `connected`, `status` (`not_configured`/`disconnected`/`connected`/`error`), `servers` (names only), `tools` (`name`, `description`, `source`), `error`. |
| POST | `/api/mcp/connect` | Connect to configured servers and discover tools. Returns the same status shape. Never returns URLs, headers or tokens. |
| GET | `/api/mcp/logs?limit=50` | Recent tool/MCP events (`event`, `tool_name`, `status`, `detail`, `created_at`). |

## Research

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/research` | Body `{"query":"...","thread_id":"web"}`. Runs the agent and returns `answer`, `citations`, `tool_logs`. `503` if `GEMINI_API_KEY` is missing. |
| GET | `/api/research/history` | Latest 50 research records. |
| DELETE | `/api/research/{id}` | Delete record (`204`). |

Example:

```bash
curl -X POST http://127.0.0.1:8003/api/research \
  -H "Content-Type: application/json" \
  -d '{"query":"What skills are required for machine learning jobs?","thread_id":"web"}'
```

## Jobs

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/jobs/search?skill=Python&location=India` | Optional `employment_type`, `experience_level`. Returns `source` (`live`/`cached`/`unavailable`), `results`, `error`, `skill`, `location`. |
| GET | `/api/jobs/history` | Recent searches with result count and source label. |
| GET | `/api/saved-jobs` | List saved jobs. |
| POST | `/api/saved-jobs` | Body: `title` (required), `company`, `location`, `employment_type`, `description`, `apply_link` (required `http`/`https`), `source`. `400` for invalid links. |
| DELETE | `/api/saved-jobs/{id}` | Delete saved job (`204`). |

Job result shape:

```json
{
  "title": "Python Developer",
  "company": "Acme",
  "location": "Pune, MH, IN",
  "employment_type": "FULLTIME",
  "description": "...",
  "apply_link": "https://jobs.example.com/1",
  "source": "live"
}
```

## Dashboard

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/dashboard` | Counts, recent research, recent searches, trending searched skills and MCP status. |
