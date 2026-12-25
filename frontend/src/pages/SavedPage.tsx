import { useEffect, useState } from "react";
import { Bookmark, ExternalLink, Trash2 } from "lucide-react";
import { api } from "../api";
import type { SavedJob } from "../types";

export default function SavedPage() {
  const [jobs, setJobs] = useState<SavedJob[]>([]);
  const [error, setError] = useState("");

  const load = async () => {
    try {
      setJobs(await api<SavedJob[]>("/saved-jobs"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load saved jobs.");
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const remove = async (id: number) => {
    try {
      await api(`/saved-jobs/${id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete the job.");
    }
  };

  return (
    <div className="p-4 lg:p-6 flex flex-col gap-4">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight">Saved jobs</h1>
        <p className="text-sm mt-1" style={{ color: "var(--muted)" }}>Roles you bookmarked from live or cached search results.</p>
      </div>
      {error && <div className="alert-error">{error}</div>}
      {jobs.length === 0 && <div className="empty-state"><Bookmark size={24} /><span className="text-sm">No saved jobs yet. Save a role from Live Jobs or Home.</span></div>}
      <div className="grid md:grid-cols-2 gap-4">
        {jobs.map((job) => (
          <article key={job.id} className="panel p-5 flex flex-col gap-3">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <Bookmark size={17} style={{ color: "var(--accent)" }} />
                <h2 className="font-bold">{job.title}</h2>
              </div>
              <span className={`chip ${job.source === "live" ? "chip-live" : "chip-cached"}`}>{job.source}</span>
            </div>
            <div className="text-sm" style={{ color: "var(--muted)" }}>{job.company} · {job.location}</div>
            {job.description && <p className="text-sm leading-6 line-clamp-4" style={{ color: "var(--muted)" }}>{job.description}</p>}
            <div className="flex items-center gap-2 mt-auto">
              <a className="btn btn-primary text-sm" href={job.apply_link} target="_blank" rel="noopener noreferrer"><ExternalLink size={14} /> Apply</a>
              <button className="btn !p-2.5" onClick={() => void remove(job.id)} aria-label="Delete saved job"><Trash2 size={15} /></button>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
