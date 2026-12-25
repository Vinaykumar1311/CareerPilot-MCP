import { useEffect, useState } from "react";
import { CheckCircle2, Moon, Sun, XCircle } from "lucide-react";
import { api, API_BASE } from "../api";

type Health = { status: string; app: string; ai_configured: boolean; tavily_configured: boolean; jsearch_configured: boolean };

export default function SettingsPage({ dark, onToggleTheme }: { dark: boolean; onToggleTheme: () => void }) {
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Health>("/health").then(setHealth).catch((err) => setError(err instanceof Error ? err.message : "Backend is not reachable."));
  }, []);

  const rows = health
    ? [
        ["Gemini LLM", health.ai_configured],
        ["Tavily web research", health.tavily_configured],
        ["JSearch live jobs", health.jsearch_configured],
      ]
    : [];

  return (
    <div className="p-4 lg:p-6 max-w-3xl flex flex-col gap-5">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight">Settings</h1>
        <p className="text-sm mt-1" style={{ color: "var(--muted)" }}>Appearance, environment status and local API endpoint.</p>
      </div>
      <div className="panel p-5 flex items-center justify-between gap-4">
        <div>
          <div className="font-bold">Appearance</div>
          <div className="text-sm" style={{ color: "var(--muted)" }}>Switch between the dark console theme and a light theme.</div>
        </div>
        <button className="btn" onClick={onToggleTheme}>
          {dark ? <Sun size={16} /> : <Moon size={16} />} {dark ? "Light mode" : "Dark mode"}
        </button>
      </div>
      <div className="panel p-5">
        <div className="font-bold">API endpoint</div>
        <div className="text-sm mt-1" style={{ color: "var(--muted)" }}>{API_BASE}</div>
        {error && <div className="alert-error mt-3">{error}</div>}
        {health && (
          <div className="flex flex-col gap-2 mt-4 text-sm">
            <div className="flex items-center gap-2"><CheckCircle2 size={16} className="text-success" /> API status: {health.status}</div>
            {rows.map(([label, ok]) => (
              <div key={String(label)} className="flex items-center gap-2">
                {ok ? <CheckCircle2 size={16} className="text-success" /> : <XCircle size={16} className="text-warning" />}
                {label}: {ok ? "configured" : "not configured"}
              </div>
            ))}
          </div>
        )}
        <p className="text-xs leading-5 mt-4" style={{ color: "var(--muted)" }}>
          MCP endpoints are configured only in the back end with MCP_SERVERS_JSON. The browser never receives the endpoint or keys.
        </p>
      </div>
    </div>
  );
}
