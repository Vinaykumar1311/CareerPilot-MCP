# CareerPilot MCP — Architecture

## System diagram

```mermaid
flowchart LR
  subgraph Browser["Browser (http://127.0.0.1:5175)"]
    UI["React 19 + Vite + Tailwind"]
    Pages["Dashboard · Research · Jobs · MCP Monitor · Saved · Settings"]
  end

  subgraph Backend["FastAPI (http://127.0.0.1:8003)"]
    API["/api routes"]
    Agent["LangChain create_agent (Gemini)"]
    MCPManager["MCPManager (MultiServerMCPClient)"]
    JSearchSvc["JSearch service + cache"]
    Research["Research service"]
    Logs["Tool log service"]
  end

  DB[("SQLite data/careerpilot.db")]
  Gemini["Google Gemini API"]
  MCPServer["Configured MCP server(s) via MCP_SERVERS_JSON"]
  Tavily["Tavily Search API"]
  JSearch["JSearch RapidAPI"]

  UI --> API
  API --> Agent
  API --> MCPManager
  API --> JSearchSvc
  API --> Research
  API --> DB
  MCPManager -->|discover + execute tools| MCPServer
  Agent -->|MCP tools| MCPServer
  Agent --> Gemini
  Agent --> Tavily
  Agent --> JSearchSvc
  JSearchSvc --> JSearch
  JSearchSvc --> DB
  Logs --> DB
```

## Components

| Layer | Path | Responsibility |
| --- | --- | --- |
| Shell | `frontend/src/App.tsx` | Routing, responsive drawer, dark/light theme. |
| Research | `frontend/src/pages/ResearchPage.tsx` | Question form, samples, history, Markdown answer, citations, tool execution log. |
| Live jobs | `frontend/src/pages/JobsPage.tsx` | Filters, source labels (`live`/`cached`/`unavailable`), saved jobs. |
| MCP monitor | `frontend/src/pages/McpPage.tsx` | Connection status, configured server names, discovered tools, tool logs, Connect/Refresh. |
| MCP manager | `backend/app/services/mcp_manager.py` | Lazily builds `MultiServerMCPClient`, discovers tools, keeps connection status and safe error text. |
| Research agent | `backend/app/services/agent.py` | LangChain agent with MCP tools, Tavily (when configured) and a JSearch tool; logs tool start/end/error. |
| Job service | `backend/app/services/jsearch.py` | JSearch calls, normalization, live cache and availability labeling. |
| Logs | `backend/app/services/logs.py` | Writes tool events to SQLite, never storing secrets. |

## Research flow

1. `POST /api/research` requires `GEMINI_API_KEY`; otherwise returns `503`.
2. `mcp_manager.ensure_tools()` connects to the configured MCP servers if needed and returns real tool objects.
3. The toolbox is: `skill_search_jobs` (always), Tavily search (only if `TAVILY_API_KEY` is set) and discovered MCP tools.
4. The agent runs with Gemini and a callback logger captures `tool_start`, `tool_end` and `tool_error` events.
5. The answer, extracted citation URLs and tool logs are saved; the browser renders them with sources and execution details.

## Data model

`research_records`, `job_searches`, `saved_jobs`, `tool_logs`. `job_searches` stores live results JSON so cached results can be served with a clear cached label.

## Security boundaries

- `MCP_SERVERS_JSON` (URLs, headers, tokens) is read only by the backend. The API returns server names and tool metadata only.
- Saved job links must be `http`/`https`.
- MCP/JSearch/Gemini errors are logged server-side and returned as generic messages.
- The original notebook endpoint is not included anywhere in this project.
