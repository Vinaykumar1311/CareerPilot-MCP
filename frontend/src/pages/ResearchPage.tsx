import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeHighlight from "rehype-highlight";
import { Bot, ExternalLink, Loader2, Search, Send, Trash2 } from "lucide-react";
import { api, jsonRequest } from "../api";
import type { ResearchRecord } from "../types";

const SAMPLES = [
  "What is the demand for generative AI?",
  "What skills are required for machine learning jobs?",
  "Which companies are hiring Python developers?",
  "What should I learn to become an AI engineer?",
  "What is the future of cloud computing?",
];

export default function ResearchPage() {
  const [query, setQuery] = useState("");
  const [history, setHistory] = useState<ResearchRecord[]>([]);
  const [current, setCurrent] = useState<ResearchRecord | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const loadHistory = async () => {
    try {
      setHistory(await api<ResearchRecord[]>("/research/history"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load research history.");
    }
  };

  useEffect(() => {
    void loadHistory();
  }, []);

  const submit = async (text: string) => {
    const clean = text.trim();
    if (!clean || loading) return;
    setQuery(clean);
    setLoading(true);
    setError("");
    try {
      const record = await api<ResearchRecord>("/research", jsonRequest("POST", { query: clean, thread_id: "web" }));
      setCurrent(record);
      await loadHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Research failed.");
    } finally {
      setLoading(false);
    }
  };

  const remove = async (id: number) => {
    try {
      await api(`/research/${id}`, { method: "DELETE" });
      if (current?.id === id) setCurrent(null);
      await loadHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete the record.");
    }
  };

  return (
    <div className="p-4 lg:p-6 grid xl:grid-cols-[260px_1fr] gap-5">
      <aside className="panel p-4 h-fit">
        <div className="font-bold text-sm">Research history</div>
        <div className="flex flex-col gap-2 mt-3 max-h-[70vh] overflow-auto scroll-thin">
          {history.length === 0 && <p className="text-xs" style={{ color: "var(--muted)" }}>No research yet.</p>}
          {history.map((item) => (
            <div
              key={item.id}
              className="rounded-xl p-2.5 cursor-pointer border"
              style={{ background: "var(--surface-2)", borderColor: current?.id === item.id ? "var(--accent)" : "var(--border)" }}
              onClick={() => setCurrent(item)}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="text-xs font-semibold line-clamp-2">{item.query}</div>
                <button className="p-1" onClick={(event) => { event.stopPropagation(); void remove(item.id); }} aria-label="Delete research record"><Trash2 size={13} /></button>
              </div>
              <div className="text-[11px] mt-1" style={{ color: "var(--muted)" }}>{new Date(item.created_at).toLocaleDateString()}</div>
            </div>
          ))}
        </div>
      </aside>

      <section className="flex flex-col gap-4 min-w-0">
        <div className="panel p-5 aurora">
          <h1 className="text-2xl font-extrabold tracking-tight flex items-center gap-2"><Bot size={20} style={{ color: "var(--accent)" }} /> Career research</h1>
          <p className="text-sm mt-1" style={{ color: "var(--muted)" }}>
            Ask the AI Career Research Agent. It uses your MCP tools, Tavily search and live JSearch jobs to answer career questions.
          </p>
          <form className="flex flex-col sm:flex-row gap-2 mt-4" onSubmit={(event) => { event.preventDefault(); void submit(query); }}>
            <input className="input" placeholder="Ask about skill demand, salaries, trends or hiring…" value={query} onChange={(event) => setQuery(event.target.value)} />
            <button className="btn btn-primary" type="submit" disabled={loading || !query.trim()}>
              {loading ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />} Research
            </button>
          </form>
          <div className="flex flex-wrap gap-2 mt-3">
            {SAMPLES.map((sample) => (
              <button key={sample} className="chip cursor-pointer" onClick={() => void submit(sample)}>{sample}</button>
            ))}
          </div>
        </div>

        {error && <div className="alert-error">{error}</div>}

        {loading && (
          <div className="panel p-5 flex items-center gap-3 text-sm" style={{ color: "var(--muted)" }}>
            <Loader2 size={16} className="animate-spin" /> Researching with tools… This can take a few seconds.
          </div>
        )}

        {current && (
          <article className="panel p-5">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <h2 className="font-bold">{current.query}</h2>
                <div className="text-xs mt-1" style={{ color: "var(--muted)" }}>{new Date(current.created_at).toLocaleString()}</div>
              </div>
              <span className="chip"><Search size={12} /> Research result</span>
            </div>
            <div className="markdown mt-4">
              <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeHighlight]}>{current.answer}</ReactMarkdown>
            </div>
            {current.citations.length > 0 && (
              <div className="mt-4 pt-4 border-t" style={{ borderColor: "var(--border)" }}>
                <div className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--muted)" }}>Sources</div>
                <div className="flex flex-col gap-1 mt-2">
                  {current.citations.map((url) => (
                    <a key={url} href={url} target="_blank" rel="noopener noreferrer" className="text-sm flex items-center gap-1 break-all text-accent">
                      <ExternalLink size={13} /> {url}
                    </a>
                  ))}
                </div>
              </div>
            )}
            {current.tool_logs.length > 0 && (
              <div className="mt-4 pt-4 border-t" style={{ borderColor: "var(--border)" }}>
                <div className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--muted)" }}>Tool execution</div>
                <div className="flex flex-col gap-2 mt-2">
                  {current.tool_logs.map((log, index) => (
                    <div key={index} className="rounded-xl p-2.5 text-xs" style={{ background: "var(--surface-2)" }}>
                      <div className="flex items-center gap-2 font-semibold">
                        <span>{log.tool_name || "tool"}</span>
                        <span className="chip !py-0.5 !text-[10px]">{log.event} · {log.status}</span>
                      </div>
                      {log.detail && <div className="mt-1 break-all" style={{ color: "var(--muted)" }}>{log.detail.slice(0, 320)}</div>}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </article>
        )}

        {!current && !loading && (
          <div className="empty-state">
            <Bot size={24} />
            <span className="text-sm">
              {history.length === 0
                ? "Ask your first career research question. If GEMINI_API_KEY is missing, you will see a clear setup error instead of a fake answer."
                : "Select a past research item from the history list, or start a new question."}
            </span>
          </div>
        )}
      </section>
    </div>
  );
}
