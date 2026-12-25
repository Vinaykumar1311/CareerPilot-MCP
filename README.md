# CareerPilot MCP — MCP-Powered Career Intelligence

CareerPilot MCP upgrades the MCP Skill Map Agent notebook into a career intelligence platform. It connects to real MCP servers with `langchain-mcp-adapters`, combines discovered MCP tools with Tavily web research and the JSearch live job API, and shows connection status, discovered tools and execution logs.

## Problem statement

Career research requires combining several sources: web articles, live job postings and external tools. Doing this by hand is slow and answers are hard to verify. CareerPilot MCP connects a research agent to real MCP tools, Tavily search and the JSearch live job API, shows which tools ran, labels live versus cached data, and refuses to fake successful tool execution.

## Features implemented

- **MCP connection manager**: configurable servers through `MCP_SERVERS_JSON`, real `MultiServerMCPClient`, connection status, server names, discovered tool list and descriptions, error handling and tool logs.
- **AI career research agent**: LangChain agent (`create_agent`) with Gemini, MCP tools, Tavily search and a JSearch job tool. Answers include citations extracted from sources.
- **Live job search**: JSearch API with skill, location, employment type and experience level filters. Every response is labeled `live`, `cached` or `unavailable`.
- **Skill demand dashboard**: real research count, job search count, saved jobs, trending searched skills chart and recent activity.
- **MCP execution monitor**: connection state, tool discovery, selected tool events, tool input/output snippets, status and errors.
- **Saved jobs**: store roles with validated `http`/`https` apply links and delete them.
- **UI**: dark futuristic career dashboard with an optional light theme, blue/violet gradients, animated research state, job cards, MCP monitor and responsive layout.

## Architecture

```mermaid
flowchart LR
  UI[React 19 + Vite + Tailwind] --> API[FastAPI]
  API --> Agent[LangChain Career Agent]
  Agent --> Gemini[Google Gemini]
  Agent --> MCP[MultiServerMCPClient]
  MCP --> MCPServer[Configured MCP Server]
  Agent --> Tavily[Tavily Search]
  Agent --> JSearch[JSearch RapidAPI]
  API --> DB[(SQLite)]
  API --> Monitor[MCP status + tool logs]
  Monitor --> DB
```

## Technology stack

- Back end: Python 3.11+, FastAPI, SQLAlchemy, SQLite, LangChain, LangGraph, `langchain-google-genai`, `langchain-tavily`, `langchain-mcp-adapters`, MCP, `httpx`.
- Front end: React 19, TypeScript, Vite, Tailwind CSS, React Router, Recharts, Framer Motion, Lucide icons, React Markdown, highlight.js.
- Tests: pytest with FastAPI TestClient; external AI, MCP and job API calls are mocked in tests.

## Project structure

```text
03-MCP-SKILL-MAP-AGENT/
├── backend/
│   ├── app/
│   │   ├── api/routes/
│   │   ├── services/agent.py
│   │   ├── services/mcp_manager.py
│   │   ├── services/jsearch.py
│   │   ├── services/dashboard.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   └── main.py
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/pages/
│   ├── src/api.ts
│   ├── src/App.tsx
│   └── .env.example
├── docs/screenshots/
└── .env.example
```

## Local setup

### Back end

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # add keys and MCP config
uvicorn app.main:app --reload --port 8003
```

### Front end

```bash
cd frontend
npm install
cp .env.example .env             # optional: VITE_API_URL
npm run dev
```

Open `http://127.0.0.1:5175`.

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | empty | Gemini key for the research agent. |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Gemini model name. |
| `TAVILY_API_KEY` | empty | Tavily web research key. |
| `RAPIDAPI_KEY` | empty | RapidAPI key for JSearch live jobs. |
| `MCP_SERVERS_JSON` | empty | JSON object of MCP server configs. Never commit real endpoints or tokens. |
| `JSEARCH_COUNTRY` | `in` | Country code for JSearch. |
| `CAREERPILOT_DATABASE_URL` | `sqlite:///./data/careerpilot.db` | SQLite database URL. |
| `CORS_ORIGINS` | `http://localhost:5175,http://127.0.0.1:5175` | Allowed front-end origins. |

Example `MCP_SERVERS_JSON` shape (use your own values):

```json
{"my_server":{"transport":"http","url":"https://your-mcp-host.example/mcp"}}
```

The original notebook endpoint and identifiers are **not** included in this project. Rotate any credentials that appeared in the notebook. The front end never receives MCP URLs, headers or API keys.

## API endpoints

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/health` | Health check and configured key flags. |
| GET | `/api/mcp/status` | MCP configuration, connection and discovered tools. |
| POST | `/api/mcp/connect` | Connect to configured MCP servers and discover tools. |
| GET | `/api/mcp/logs` | Recent MCP/tool execution logs. |
| POST | `/api/research` | Run the AI career research agent and save the record. |
| GET | `/api/research/history` | Recent research records. |
| DELETE | `/api/research/{id}` | Delete a research record. |
| GET | `/api/jobs/search` | Live, cached or unavailable job search with filters. |
| GET | `/api/jobs/history` | Job search history with result counts and source labels. |
| GET/POST | `/api/saved-jobs` | List or save a job. |
| DELETE | `/api/saved-jobs/{id}` | Delete a saved job. |
| GET | `/api/dashboard` | Dashboard counts, trending skills, recent activity and MCP status. |

Interactive API docs: `http://127.0.0.1:8003/docs`.

## Testing

```bash
cd backend
python -m pytest -q
```

Observed result: **17 passed**. Tests mock research, job APIs and MCP state; they cover MCP not-configured status, unavailable/live/cached job results, research persistence, missing-key 503, saved jobs URL validation, dashboard data, SQLite file persistence across a fresh connection, CORS origin checks, retry policy, and SSRF protection for MCP URL tools (localhost, private IPs, metadata IP and non-HTTP schemes are blocked).

Front end check:

```bash
cd frontend
npm run build
```

Observed result: TypeScript check and production Vite build passed.

### Live verification

With real credentials and a local stdio MCP server (`mcp-server-fetch`), the running app was verified for MCP connection, tool discovery (`fetch`), direct tool execution, research-agent tool execution, Tavily research with citations, and JSearch live jobs. See `TEST_REPORT.md`.

MCP tools are not simulated. If a server is not configured, the app reports `not_configured`; if connection fails, it reports `error`. Tests replace these external calls with mocks only in the automated test suite.

## Security notes

- API keys and MCP server configuration are read only from the back-end environment.
- MCP endpoint URLs and headers are never returned to the browser; only server names and tool metadata are shown.
- Saved job links must be valid `http` or `https` URLs.
- Research answers and job results are labeled honestly as live, cached or unavailable.
- CORS is restricted to local front-end origins by default.
- **SSRF protection for MCP URL tools:** the MCP manager wraps any discovered tool that accepts a `url` field. It allows only `http`/`https`, blocks localhost/internal hostnames, resolves the hostname, and rejects private, loopback, link-local, metadata (169.254.169.254), CGNAT, reserved and IPv4-mapped private addresses. Verified live: `127.0.0.1`, `localhost` and `169.254.169.254` are blocked while `https://example.com` is allowed. DNS rebinding after the check is not fully prevented.

## Important implementation decisions

- **Model:** `gemini-3.5-flash-lite` is the default because `gemini-2.5-flash` is not available to new Google AI Studio keys.
- **MCP transport:** a local stdio server (`mcp-server-fetch==2026.7.10`) is used because no external MCP endpoint was supplied. The version is pinned because newer releases need MCP 2.x and older releases fail with httpx 0.28. Treat `MCP_SERVERS_JSON` as admin-only configuration: stdio entries can start a local command.
- **JSearch:** uses the current `/search-v2` endpoint and reads jobs from `data.data.jobs` (or compatible shapes). Results are saved and labelled `live`; API errors fall back to the latest cached result for the same query, or `unavailable` with the real error message.
- **Retries:** the research agent retries transient 429/5xx failures up to 3 attempts with bounded exponential backoff and jitter. The LangChain model also uses `max_retries=3`. Permanent errors such as invalid credentials are not retried.
- **Lazy loading:** route pages are loaded with `React.lazy` and `Suspense`; the initial bundle is about 274 kB (88 kB gzip).
- **No authentication:** local single-user app; add authentication before public hosting.

## Deployment

- **Back end**: deploy `backend/` to Render, Railway, Fly.io or a similar Python host. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Add all environment variables.
- **Front end**: deploy `frontend/` to Vercel, Netlify or Cloudflare Pages. Set `VITE_API_URL` and build with `npm run build`.
- MCP connections are made from the server. Keep MCP credentials on the server only.
- SQLite is suitable for a single small instance. For multi-instance production, replace it with PostgreSQL.
- Add the deployed front-end origin to `CORS_ORIGINS`.

## Screenshots

Screenshots were captured from the running app with Playwright (Chromium).

| Dashboard | Career research result | MCP monitor |
| --- | --- | --- |
| ![Dashboard](docs/screenshots/dashboard.png) | ![Research](docs/screenshots/main-feature.png) | ![MCP monitor](docs/screenshots/mcp-monitor.png) |

| Live jobs | Light theme | Mobile |
| --- | --- | --- |
| ![Live jobs](docs/screenshots/jobs-live.png) | ![Light theme](docs/screenshots/dashboard-alt-theme.png) | ![Mobile](docs/screenshots/mobile.png) |

More images: `docs/screenshots/mobile-menu.png`, `docs/screenshots/secondary-page.png`, `docs/screenshots/research-error.png` and `docs/screenshots/jobs-unavailable.png` (earlier missing-key audit).

## More documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Features](docs/FEATURES.md)
- [Installation guide](docs/INSTALLATION.md)
- [API documentation](docs/API.md)
- [Environment configuration](docs/ENVIRONMENT.md)
- [Test report](TEST_REPORT.md)
- [Interview preparation](INTERVIEW_PREPARATION.md)
