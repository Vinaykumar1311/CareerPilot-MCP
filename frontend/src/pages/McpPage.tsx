import { useEffect, useState } from "react";
import { Cpu, Loader2, PlugZap, RefreshCw, Wrench } from "lucide-react";
import { api } from "../api";
import type { MCPStatus, ToolLog } from "../types";

export default function McpPage() {
  const [status, setStatus] = useState<MCPStatus | null>(null);
  const [logs, setLogs] = useState<ToolLog[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const load = async () => {
    try {
      const [statusData, logsData] = await Promise.all([
        api<MCPStatus>("/mcp/status"),
        api<ToolLog[]>("/mcp/logs"),
      ]);
      setStatus(statusData);
      setLogs(logsData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load MCP status.");
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const connect = async () => {
    setBusy(true);
    setError("");
    try {
      setStatus(await api<MCPStatus>("/mcp/connect", { method: "POST" }));
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "MCP connection failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="p-4 lg:p-6 flex flex-col gap-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight">MCP execution monitor</h1>
          <p className="text-sm mt-1" style={{ color: "var(--muted)" }}>
            Connection status, discovered tools and tool execution logs. Configure your own endpoint with MCP_SERVERS_JSON.
          </p>
        </div>
        <div className="flex gap-2">
          <button className="btn" onClick={() => void load()}><RefreshCw size={15} /> Refresh</button>
          <button className="btn btn-primary" onClick={() => void connect()} disabled={busy}>
            {busy ? <Loader2 size={15} className="animate-spin" /> : <PlugZap size={15} />} Connect
          </button>
        </div>
      </div>

      {error && <div className="alert-error">{error}</div>}

      {status && (
        <div className="grid lg:grid-cols-3 gap-4">
          <div className="panel p-5">
            <div className="flex items-center gap-2 font-bold"><Cpu size={17} /> Connection</div>
            <div className="flex flex-col gap-2 text-sm mt-3">
              <div className="flex items-center justify-between"><span style={{ color: "var(--muted)" }}>Configured</span><span>{status.configured ? "yes" : "no"}</span></div>
              <div className="flex items-center justify-between"><span style={{ color: "var(--muted)" }}>Connected</span><span>{status.connected ? "yes" : "no"}</span></div>
              <div className="flex items-center justify-between">
                <span style={{ color: "var(--muted)" }}>Status</span>
                <span className={`chip ${status.connected ? "chip-live" : status.status === "error" ? "chip-unavailable" : "chip-cached"}`}>{status.status}</span>
              </div>
            </div>
            {status.error && <p className="text-xs mt-3 text-danger">{status.error}</p>}
            {!status.configured && (
              <p className="text-xs mt-2 leading-5" style={{ color: "var(--muted)" }}>
                Add your own server config to <code>backend/.env</code> as <code>MCP_SERVERS_JSON</code>, then restart the backend and press Connect.
              </p>
            )}
          </div>

          <div className="panel p-5 lg:col-span-2">
            <div className="flex items-center gap-2 font-bold"><Wrench size={17} /> Discovered tools ({status.tools.length})</div>
            <div className="flex flex-col gap-2 mt-3 max-h-64 overflow-auto scroll-thin">
              {status.tools.length === 0 && <p className="text-sm" style={{ color: "var(--muted)" }}>{status.connected ? "Connected, but the server returned no tools." : "No MCP tools discovered yet. Configure a server and connect."}</p>}
              {status.tools.map((tool) => (
                <div key={tool.name} className="rounded-xl p-3" style={{ background: "var(--surface-2)" }}>
                  <div className="flex items-center gap-2 text-sm font-semibold">
                    <span>{tool.name}</span>
                    <span className="chip !py-0.5 !text-[10px]">{tool.source}</span>
                  </div>
                  {tool.description && <p className="text-xs mt-1" style={{ color: "var(--muted)" }}>{tool.description}</p>}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      <div className="panel p-5">
        <h2 className="font-bold">Tool execution logs</h2>
        <div className="flex flex-col gap-2 mt-3">
          {logs.length === 0 && <p className="text-sm" style={{ color: "var(--muted)" }}>No tool activity yet.</p>}
          {logs.map((log) => (
            <div key={log.id} className="rounded-xl p-3 text-xs" style={{ background: "var(--surface-2)" }}>
              <div className="flex flex-wrap items-center gap-2 font-semibold">
                <span>{log.event}</span>
                {log.tool_name && <span className="chip !py-0.5 !text-[10px]">{log.tool_name}</span>}
                <span className={`chip !py-0.5 !text-[10px] ${log.status === "ok" ? "chip-live" : log.status === "error" ? "chip-unavailable" : "chip-cached"}`}>{log.status}</span>
                <span className="ml-auto" style={{ color: "var(--muted)" }}>{new Date(log.created_at).toLocaleString()}</span>
              </div>
              {log.detail && <p className="mt-1 break-all" style={{ color: "var(--muted)" }}>{log.detail.slice(0, 500)}</p>}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
