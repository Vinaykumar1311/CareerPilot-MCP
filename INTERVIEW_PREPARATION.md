# CareerPilot MCP — Interview Preparation

Based on the actual source code in `03-MCP-SKILL-MAP-AGENT`.

## 1. Problem statement

Career research needs multiple sources: web articles, live job listings and external
tools exposed through MCP. Manual searching is slow, and AI answers are hard to trust if
tool use is hidden. CareerPilot MCP connects a research agent to real MCP tools, Tavily
and JSearch, records tool execution, labels live/cached data, and blocks MCP fetches to
local or private network targets.

## 2. Why the project was developed

The original MCP Skill Map Agent notebook connected to an MCP server but did not provide
a usable workspace, honest status reporting or deployment-ready controls. This project
adds a connection manager, tool discovery, live logs, citations, live job search, saved
jobs and an SSRF guard around URL-capable MCP tools.

## 3. Architecture

- **Front end:** React 19 + TypeScript + Vite + Tailwind. Lazy-loaded pages: dashboard,
  research, live jobs, MCP monitor, saved jobs, settings.
- **API:** FastAPI routers for health, mcp, research, jobs, dashboard.
- **Agent:** `app/services/agent.py` builds a LangChain `create_agent` with the Gemini
  model, discovered MCP tools, `skill_search_jobs` and `TavilySearch`.
- **MCP manager:** `app/services/mcp_manager.py` uses `MultiServerMCPClient` to connect
  and discover tools, wraps URL tools with an SSRF guard, and records logs.
- **Data:** SQLite via SQLAlchemy (`ResearchRecord`, `JobSearch`, `SavedJob`, `ToolLog`).

## 4. Technology choices

- **langchain-mcp-adapters + MCP 1.x:** converts MCP tools into LangChain tools the agent
  can call. Versions are pinned because newer `mcp-server-fetch` needs MCP 2.x.
- **Local stdio MCP server (`mcp-server-fetch==2026.7.10`):** a real MCP server with a
  `fetch` tool, used because no external MCP endpoint was provided.
- **LangChain `create_agent`:** tool calling loop with a callback handler for execution
  logs. No checkpointer is used, so full-request retry is safe.
- **Tavily + JSearch:** Tavily for web research; JSearch `/search-v2` for live jobs.
- **SQLite + JSON columns:** stores citations and tool logs with each research record.
- **Lazy route loading:** reduces initial JS to about 274 kB (88 kB gzip).

## 5. Back-end workflow

1. `POST /api/mcp/connect` calls `mcp_manager.connect()`, builds
   `MultiServerMCPClient(config)`, discovers tools with `get_tools()`, wraps URL tools,
   and stores tool names/descriptions. Config URLs and headers are not returned.
2. `POST /api/research` calls `run_research(query, thread_id)`.
3. `run_research` ensures MCP tools, builds local tools, creates the agent and invokes it
   with a `ToolLogger` callback. Tool start/end/error events are appended to logs.
4. The answer's URLs become citations (with fallback to URLs inside tool outputs).
5. The record and tool logs are saved; `/api/research/history` lists them.
6. Jobs routes call `search_and_cache`, which saves live results or falls back to the
   latest cached result; otherwise it returns `unavailable` with the real error.

## 6. AI integration

- Model from `GEMINI_MODEL` (default `gemini-3.5-flash-lite`) with `max_retries=3`.
- `run_research` uses `call_with_retry_async` (3 attempts, bounded 0.5–4 s backoff with
  jitter, transient status codes only).
- The agent has no checkpointer, so retrying the whole invocation cannot duplicate state.
- System prompt instructs the agent to use tools, include source links and never invent
  jobs or statistics.

## 7. Database design

- `ResearchRecord`: id, thread_id, query, answer, citations_json, tool_logs_json,
  created_at.
- `JobSearch`: id, skill, location, employment_type, experience_level, source
  (`live`/`cached`/`unavailable`), results_json, error, created_at.
- `SavedJob`: title, company, location, employment_type, description, apply_link
  (validated http/https), source, saved_at.
- `ToolLog`: event, tool_name, status, detail, created_at.

## 8. Important algorithms and concepts

- **SSRF guard (`validate_fetch_url`):**
  1. Allow only `http`/`https` and require a hostname.
  2. Reject `localhost`, `metadata`, `metadata.google.internal`, `metadata.goog`,
     `instance-data` and suffixes `.localhost`, `.internal`, `.local`, `.home.arpa`.
  3. Resolve with `socket.getaddrinfo(host, port)`.
  4. Reject if any resolved IP is not globally routable: `ipaddress.ip_address(ip).is_global`
     is False for loopback, private, link-local (169.254.0.0/16, fe80::/10), CGNAT,
     reserved, multicast and unspecified. This covers IPv4-mapped private IPv6.
- **Tool wrapping:** `_wrap_url_tool` checks the tool's `args_schema` for a `url`
  property and returns `tool.model_copy(update={"coroutine": guarded})`. A tool with a
  `url` field but no async coroutine is skipped rather than exposed unguarded.
- **Caching:** latest `live` row for the same search parameters is reused on API failure.
- **Retry with jitter:** bounded exponential backoff; permanent errors fail fast.

## 9. API communication

- Front end uses `VITE_API_URL` (default `http://127.0.0.1:8003`).
- `GET /api/mcp/status` returns `configured`, `connected`, `status`, `servers` (names
  only), `tools` and a generic `error`.
- `POST /api/mcp/connect` returns the new snapshot.
- `GET /api/mcp/logs?limit=` returns up to 200 recent logs.
- `GET /api/jobs/search` returns `{source, results, error, skill, location}`.
- Errors map to 400/404/422/502/503 with short messages.

## 10. Error handling

- Missing key → 503 with setup message.
- Research failure → logged with `logger.exception`, 502 generic message.
- MCP connect failure → status `error`, generic message, log entry; stack trace only on
  server.
- JSearch failure → cached result if available, otherwise `unavailable` with the real
  message.
- Blocked MCP URL → `ValueError("Blocked URL: ...")`, surfaced as a tool error.
- The SSRF guard can fail connection setup for a tool only by skipping that tool; normal
  tools still load.

## 11. Security considerations

- Keys and MCP config only in backend env; `.env` ignored by Git.
- API never returns MCP URLs, headers or tokens.
- SSRF guard blocks localhost, private IPs, link-local/metadata IPs and non-HTTP schemes.
- Saved job links must be http/https with a host.
- CORS is an explicit origin list.
- Stdio MCP entries execute a local command: `MCP_SERVERS_JSON` is trusted admin config.
- **Limits:** DNS rebinding after validation is not fully prevented; external HTTP tools
  with redirects could still redirect unless the server revalidates; no authentication.

## 12. Technical challenges

1. MCP package compatibility: newer `mcp-server-fetch` releases need MCP 2.x.
2. JSearch moved from `/search` to `/search-v2` and nests jobs under `data.data.jobs`.
3. MCP `fetch` can reach localhost and cloud metadata endpoints (SSRF).
4. A model's tool calls need honest logs and retry safety.
5. Tool callback naming: a single `last_name` works for sequential calls.

## 13. Solutions implemented

1. Pinned `mcp-server-fetch==2026.7.10` with MCP 1.27 and added a compatibility comment.
2. Updated `jsearch.py` URL and nested response parsing; added live tests.
3. Added `validate_fetch_url` and tool wrapping; verified live blocking of `127.0.0.1`,
   `localhost`, `169.254.169.254` while `https://example.com` succeeds.
4. Retry helper only retries transient errors; agent has no checkpointer so retry is safe.
5. Logs recorded from LangChain callbacks into `ToolLog`.

## 14. Limitations

- SSRF check happens before the fetch; DNS rebinding and HTTP redirects are not fully
  mitigated by the app alone.
- No per-user auth or rate limiting.
- SQLite single-instance only.
- MCP tool descriptions are truncated to 400 chars in status.
- Upstream Gemini 503 can still occur after retries.
- Only tools with an async coroutine and a `url` field are supported by the guard.

## 15. Future improvements

- Enforce egress allowlist at the network layer or a proxy, and re-check redirects.
- Add authentication, audit logs and quotas.
- Add streaming progress for research and per-tool timeouts.
- Store tool logs in a separate searchable table with retention.
- Support MCP auth headers and remote transports safely.

## Realistic interview questions and answers

**Q: What is MCP?**
A: Model Context Protocol is an open standard that lets an AI host discover and call tools
from external servers. Here, `MultiServerMCPClient` connects to configured servers,
discovers tools, and adapts them into LangChain tools for the agent.

**Q: Why is SSRF a risk with an MCP fetch tool?**
A: If the agent can be influenced to fetch an internal URL, it could read
`http://127.0.0.1:...`, private network services or cloud metadata at
`169.254.169.254`. The tool runs on the server, so it has the server's network access.

**Q: How does your SSRF guard work?**
A: `validate_fetch_url` checks the scheme and hostname, then resolves the host with
`getaddrinfo` and rejects the request if any IP is not `is_global`. That covers loopback,
RFC1918 private ranges, link-local/metadata, CGNAT, reserved and IPv4-mapped IPv6.

**Q: How do you attach the guard to MCP tools?**
A: After `get_tools()`, `_wrap_url_tool` checks the JSON schema for a `url` property and
replaces the tool's coroutine via `model_copy` with a wrapper that validates the URL
before calling the original. Tools without `url` are unchanged. A URL tool without an
async coroutine is skipped.

**Q: What are the guard's weaknesses?**
A: DNS rebinding after validation and HTTP redirects handled inside the MCP server are
not fully covered. The strongest fix is an egress firewall or HTTP proxy that enforces
the same rules on every connection.

**Q: How do you manage the MCP dependency versions?**
A: `mcp-server-fetch` was pinned to 2026.7.10 because newer releases require MCP 2.x and
older releases failed with httpx 0.28. The pins are documented in `requirements.txt`.

**Q: How does JSearch caching work?**
A: On success, results are stored with `source="live"`. On `JobConfigurationError` or
`JobAPIError`, the latest matching `live` row is returned as `source="cached"`. If none
exists, an `unavailable` row is stored and returned with the error string.

**Q: How does the agent retry without duplicating data?**
A: The agent has no checkpointer, so `call_with_retry_async` can re-run `ainvoke` safely.
Only transient errors are retried. Database records are saved only after a successful
answer.

**Q: How does the app avoid showing fake tool execution?**
A: Tools come from the configured MCP server or real Tavily/JSearch clients. If MCP is
not configured, status is `not_configured`; failures log errors and return honest
messages. Tool logs are created from actual callback events.

**Q: How is the front end kept small?**
A: Route pages use `React.lazy`. The entry bundle is about 274 kB (88 kB gzip), while
markdown/highlight and charts load with the pages that use them.

**Q: How would you deploy this safely?**
A: Add authentication, put the backend behind TLS, restrict CORS, run MCP servers with
least privilege, enforce egress rules, use Postgres for multi-instance, and add rate
limits and audit logging.
