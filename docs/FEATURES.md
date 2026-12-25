# CareerPilot MCP — Features

Built from the MCP skill-map notebook. Preserves MCP tools + Tavily + JSearch + Gemini and upgrades the notebook into a career intelligence app with a real connection manager, monitor and saved jobs.

## Feature status

| Feature | Status | Notes |
| --- | --- | --- |
| MCP server configuration | Verified live (unconfigured) and with a local stdio test server | `MCP_SERVERS_JSON` holds server configs server-side. |
| MCP connection | Verified not_configured path in browser/API; adapter connect verified with a local test MCP server in a standalone QA script | Configured but unreachable servers report `error` with a safe message. |
| Tool discovery | Verified with the local test MCP server (`add` tool discovered) | UI shows tool names and descriptions only. |
| Tool execution | Verified with the local test MCP server in a standalone QA script | Execution through the research agent requires `GEMINI_API_KEY`; not live-verified. |
| Tavily research | Implemented; live call not verified | Tool is added only when `TAVILY_API_KEY` is set. |
| JSearch integration | Verified unavailable labeling live; live results with mocks | Missing key returns source `unavailable` with `RAPIDAPI_KEY` message; cached results are served with a `cached` label. |
| Job listings | Verified live (unavailable state) | Filters: skill, location, employment type, experience level. |
| Saved jobs | Verified live in browser and API | Rejects non-http(s) links; save and delete in UI. |
| AI research agent | Error path verified live; mocked tests cover success | Missing key returns 503 with a clear message; no fake answer is shown. |
| MCP monitor + tool logs | Verified live | Connection state, tools, execution log events. |
| Dashboard | Verified live | Research/job/saved counts, trending searched skills chart, MCP status, recent activity. |
| Light/dark theme | Verified live | Dark default; light theme available and persisted. |
| Responsive layout | Verified live | Mobile drawer navigation, no horizontal overflow. |

## Known limits

- Live MCP tool execution inside the research agent needs both a configured MCP server and `GEMINI_API_KEY`.
- The research endpoint is synchronous; long research requests can take several seconds.
- Without keys the app shows `not_configured` / `unavailable` states honestly and never simulates results.
- There is no authentication; this is a single-user local workspace.
