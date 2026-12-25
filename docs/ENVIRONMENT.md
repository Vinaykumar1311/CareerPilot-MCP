# CareerPilot MCP — Environment Configuration

Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env`. Never commit real `.env` files.

## Back end

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `GEMINI_API_KEY` | For research | empty | Gemini key for the LangChain career agent. |
| `GEMINI_MODEL` | No | `gemini-3.5-flash-lite` | Gemini model name. |
| `TAVILY_API_KEY` | Optional | empty | Enables the Tavily web-search tool. Without it the agent runs without web search. |
| `RAPIDAPI_KEY` | For live jobs | empty | RapidAPI key for JSearch (`jsearch.p.rapidapi.com`). Without it job search returns `unavailable`. |
| `JSEARCH_COUNTRY` | No | `in` | Country code sent to JSearch. |
| `MCP_SERVERS_JSON` | For MCP tools | empty | JSON object mapping server names to transport configs. Supports `MultiServerMCPClient` transports (for example `http` with `url`, or `stdio` with `command`/`args`). Keep tokens in the server-side env only. |
| `CAREERPILOT_DATABASE_URL` | No | `sqlite:///./data/careerpilot.db` | SQLAlchemy database URL. |
| `CORS_ORIGINS` | No | `http://localhost:5175,http://127.0.0.1:5175` | Allowed browser origins. |

## Front end

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `VITE_API_URL` | No | `http://127.0.0.1:8003` | Back-end base URL. Never put secrets in `VITE_*` values. |

## `MCP_SERVERS_JSON` examples

HTTP server:

```json
{"my_server":{"transport":"http","url":"https://your-mcp-host.example/mcp"}}
```

Local stdio server:

```json
{"local_tools":{"transport":"stdio","command":"python","args":["C:/path/to/your_server.py"]}}
```

Use your own values. The original notebook endpoint is not included and must not be committed.

## Key sources

- Gemini: Google AI Studio.
- Tavily: tavily.com API keys.
- JSearch: RapidAPI marketplace listing for JSearch.

## Verification

```bash
curl http://127.0.0.1:8003/api/health
# {"status":"ok","app":"CareerPilot MCP","ai_configured":true,"tavily_configured":true,"jsearch_configured":true}
```
