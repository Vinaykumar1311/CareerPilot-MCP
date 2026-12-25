# CareerPilot MCP — Test Report

Date: 2026-12-25
Ports: backend 8003, frontend 5175

## Automated back-end tests

```bash
cd backend
python -m pytest -q
```

Result: **17 passed** (10 original + 7 new retry and security tests).

Coverage includes: health flags, MCP not-configured status/connect/logs, unavailable
and live/cached job search, research persistence and history, missing-key 503, saved
job URL validation, dashboard, SQLite persistence, CORS origin checks, and:

- transient 503 retried by sync and async retry helpers; permanent 401 not retried;
- SSRF guard blocks `localhost`, `127.0.0.1`, `10.0.0.5`, `169.254.169.254`,
  `::ffff:127.0.0.1`, `file://` and `metadata.google.internal`;
- SSRF guard allows a public HTTPS host;
- unresolvable hostnames are blocked;
- the wrapped MCP `fetch` tool refuses a private URL before calling the server;
- tools without a `url` field are left unchanged.

## Front-end checks

```bash
cd frontend
npm run build
```

Result: TypeScript check and Vite production build passed. Route pages are lazy-loaded.
Initial bundle: `index-*.js` 273.81 kB (87.66 kB gzip); research chunk 352.88 kB
(107.56 kB gzip); dashboard chunk 436.03 kB (125.93 kB gzip).

## Live API verification (real services)

| Check | Result |
| --- | --- |
| MCP connection | `connected: true`, server `web_fetch`, tool `fetch` |
| MCP direct execution | `fetch(https://example.com)` returned real page content |
| MCP research-agent execution | Research query called `fetch`; returned example.com summary |
| SSRF guard (live) | `127.0.0.1`, `localhost`, `169.254.169.254` blocked; `https://example.com` allowed |
| Tavily research | 201, 3891 chars, 4 citations, 30.78 s, `tavily_search` log `ok` |
| JSearch live jobs | 200, source `live`, 10 results, 6.35 s |
| MCP logs | `mcp_connect`, `tool_start`, `tool_end` entries recorded |

## Browser / screenshots

Headless Chromium captured `docs/screenshots/dashboard.png`,
`dashboard-alt-theme.png`, `main-feature.png` (real research result),
`jobs-live.png`, `mcp-monitor.png`, `mobile.png`.

## Known limits

- SSRF check resolves DNS at validation time; DNS rebinding after the check is not fully
  prevented.
- A stdio MCP entry can start a local command; `MCP_SERVERS_JSON` must be admin-only.
- Intermittent upstream Gemini 503 can occur after retries.
- No authentication; local single-user only.
- `gemini-2.5-flash` is unavailable to new keys; default is `gemini-3.5-flash-lite`.
