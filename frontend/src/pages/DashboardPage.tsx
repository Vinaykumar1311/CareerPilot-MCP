import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Briefcase, Cpu, FileSearch, Bookmark, Loader2, Radar } from "lucide-react";
import { api } from "../api";
import type { DashboardData } from "../types";

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<DashboardData>("/dashboard").then(setData).catch((err) => setError(err instanceof Error ? err.message : "Could not load the dashboard."));
  }, []);

  if (!data) {
    return (
      <div className="p-6">
        {error ? (
          <div className="alert-error max-w-xl">{error}</div>
        ) : (
          <div className="flex items-center gap-2 text-sm" style={{ color: "var(--muted)" }}>
            <Loader2 size={16} className="animate-spin" /> Loading dashboard…
          </div>
        )}
      </div>
    );
  }

  const cards = [
    { label: "Research queries", value: data.research_count, icon: FileSearch },
    { label: "Job searches", value: data.job_search_count, icon: Briefcase },
    { label: "Saved jobs", value: data.saved_jobs, icon: Bookmark },
  ];

  return (
    <div className="p-4 lg:p-6 flex flex-col gap-5">
      <div className="panel p-6 aurora">
        <div className="chip mb-3"><Radar size={13} /> Career intelligence dashboard</div>
        <h1 className="text-3xl lg:text-4xl font-extrabold tracking-tight">See where skills meet demand.</h1>
        <p className="text-sm mt-2 max-w-2xl" style={{ color: "var(--muted)" }}>
          Search live jobs through JSearch, run web research with Tavily, and monitor your MCP connection and tool calls.
        </p>
        <div className="flex flex-wrap gap-2 mt-4">
          <Link to="/research" className="btn btn-primary">Start research</Link>
          <Link to="/jobs" className="btn">Search live jobs</Link>
          <Link to="/mcp" className="btn">Open MCP monitor</Link>
        </div>
      </div>

      {error && <div className="alert-error">{error}</div>}

      <div className="grid sm:grid-cols-3 gap-4">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="panel p-5">
              <div className="flex items-center justify-between">
                <div className="text-sm" style={{ color: "var(--muted)" }}>{card.label}</div>
                <Icon size={18} style={{ color: "var(--accent)" }} />
              </div>
              <div className="text-3xl font-extrabold mt-2">{card.value}</div>
            </div>
          );
        })}
      </div>

      <div className="grid lg:grid-cols-[1.2fr_0.8fr] gap-5">
        <div className="panel p-5">
          <h2 className="font-bold">Trending searched skills</h2>
          <p className="text-xs mt-1" style={{ color: "var(--muted)" }}>Counted from your local job searches.</p>
          {data.trending_skills.length === 0 ? (
            <p className="text-sm mt-4" style={{ color: "var(--muted)" }}>No search data yet.</p>
          ) : (
            <div className="h-64 mt-4">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.trending_skills}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis dataKey="skill" tick={{ fontSize: 12, fill: "var(--muted)" }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "var(--muted)" }} />
                  <Tooltip contentStyle={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 12, color: "var(--text)" }} labelStyle={{ color: "var(--text)" }} />
                  <Bar dataKey="count" fill="var(--accent)" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="panel p-5">
          <div className="flex items-center gap-2 font-bold"><Cpu size={17} /> MCP connection</div>
          <div className="mt-3 flex flex-col gap-2 text-sm">
            <div className="flex items-center justify-between">
              <span style={{ color: "var(--muted)" }}>Status</span>
              <span className={`chip ${data.mcp.connected ? "chip-live" : "chip-unavailable"}`}>{data.mcp.status}</span>
            </div>
            <div className="flex items-center justify-between">
              <span style={{ color: "var(--muted)" }}>Configured servers</span>
              <span>{data.mcp.servers.length}</span>
            </div>
            <div className="flex items-center justify-between">
              <span style={{ color: "var(--muted)" }}>Discovered tools</span>
              <span>{data.mcp.tools.length}</span>
            </div>
            {data.mcp.error && <p className="text-xs mt-1 text-danger">{data.mcp.error}</p>}
          </div>
          <Link to="/mcp" className="btn btn-violet w-full mt-4">Open MCP monitor</Link>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-5">
        <div className="panel p-5">
          <h2 className="font-bold">Recent research</h2>
          <div className="flex flex-col gap-2 mt-3">
            {data.recent_research.length === 0 && <p className="text-sm" style={{ color: "var(--muted)" }}>No research yet.</p>}
            {data.recent_research.map((item) => (
              <div key={item.id} className="rounded-xl p-3" style={{ background: "var(--surface-2)" }}>
                <div className="text-sm font-semibold">{item.query}</div>
                <div className="text-xs mt-1 line-clamp-2" style={{ color: "var(--muted)" }}>{item.answer}</div>
              </div>
            ))}
          </div>
        </div>
        <div className="panel p-5">
          <h2 className="font-bold">Recent job searches</h2>
          <div className="flex flex-col gap-2 mt-3">
            {data.recent_searches.length === 0 && <p className="text-sm" style={{ color: "var(--muted)" }}>No searches yet.</p>}
            {data.recent_searches.map((item) => (
              <div key={item.id} className="rounded-xl p-3 flex items-center justify-between gap-3" style={{ background: "var(--surface-2)" }}>
                <div>
                  <div className="text-sm font-semibold">{item.skill} · {item.location}</div>
                  <div className="text-xs" style={{ color: "var(--muted)" }}>{item.result_count} results</div>
                </div>
                <span className={`chip ${item.source === "live" ? "chip-live" : item.source === "cached" ? "chip-cached" : "chip-unavailable"}`}>{item.source}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
