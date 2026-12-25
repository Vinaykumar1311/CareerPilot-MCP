# CareerPilot MCP — Installation Guide

## Requirements

- Python 3.11 or newer
- Node.js 20 or newer and npm
- `GEMINI_API_KEY` for research
- `RAPIDAPI_KEY` (RapidAPI JSearch) for live jobs
- `TAVILY_API_KEY` for web research
- Your own MCP server endpoint for MCP tools

## Back end (port 8003)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows Git Bash: source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env             # add keys and MCP_SERVERS_JSON
python -m uvicorn app.main:app --host 127.0.0.1 --port 8003
```

Check: `curl http://127.0.0.1:8003/api/health`. API docs: `http://127.0.0.1:8003/docs`.

The requirements include `langchain-mcp-adapters` and `mcp`. If they were not installed in your Python environment, run `pip install -r requirements.txt` again.

## Front end (port 5175)

```bash
cd frontend
npm install
cp .env.example .env             # optional: VITE_API_URL=http://127.0.0.1:8003
npm run dev -- --port 5175 --strictPort
```

Open `http://127.0.0.1:5175`.

## MCP configuration

Add your own servers to `backend/.env`:

```env
MCP_SERVERS_JSON={"my_server":{"transport":"http","url":"https://your-mcp-host.example/mcp"}}
```

Use your own endpoint and never commit real endpoints or identifiers. The notebook endpoint is intentionally not included.

## Tests and build

```bash
cd backend && python -m pytest -q        # 10 passed
cd frontend && npm run build             # tsc --noEmit + vite build
```

## Reset local data

Stop the backend, delete `backend/data/careerpilot.db`, and start the backend again.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| MCP status is `not_configured` | Set `MCP_SERVERS_JSON` in `backend/.env` and restart the backend. |
| MCP status is `error` | Check the server URL/transport and that the server is reachable from this machine. |
| "The MCP adapter package is not installed" | Run `pip install -r requirements.txt` in the backend environment. |
| Job search shows `unavailable` | Add `RAPIDAPI_KEY` from RapidAPI (JSearch) and restart the backend. |
| Research returns 503 | Add `GEMINI_API_KEY`. |
| CORS error | Add the front-end origin to `CORS_ORIGINS`. |
