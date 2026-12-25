import { useState } from "react";
import { BookmarkPlus, Briefcase, ExternalLink, Loader2, Search } from "lucide-react";
import { api, jsonRequest } from "../api";
import type { JobSearchResponse, SavedJob } from "../types";

export default function JobsPage() {
  const [skill, setSkill] = useState("Python developer");
  const [location, setLocation] = useState("India");
  const [employmentType, setEmploymentType] = useState("");
  const [experienceLevel, setExperienceLevel] = useState("");
  const [result, setResult] = useState<JobSearchResponse | null>(null);
  const [savedLinks, setSavedLinks] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const search = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!skill.trim() || loading) return;
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams({ skill: skill.trim(), location: location.trim() || "India" });
      if (employmentType) params.set("employment_type", employmentType);
      if (experienceLevel) params.set("experience_level", experienceLevel);
      setResult(await api<JobSearchResponse>(`/jobs/search?${params.toString()}`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Job search failed.");
    } finally {
      setLoading(false);
    }
  };

  const saveJob = async (job: JobSearchResponse["results"][number]) => {
    try {
      await api<SavedJob>("/saved-jobs", jsonRequest("POST", { ...job, source: result?.source ?? "live" }));
      setSavedLinks((prev) => new Set(prev).add(job.apply_link));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save the job.");
    }
  };

  const sourceClass = result?.source === "live" ? "chip-live" : result?.source === "cached" ? "chip-cached" : "chip-unavailable";

  return (
    <div className="p-4 lg:p-6 flex flex-col gap-5">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight">Live job search</h1>
        <p className="text-sm mt-1" style={{ color: "var(--muted)" }}>
          Results come from the JSearch API. Live, cached and unavailable results are always labeled.
        </p>
      </div>

      <form className="panel p-5 grid md:grid-cols-2 xl:grid-cols-5 gap-3 items-end" onSubmit={search}>
        <div className="xl:col-span-2">
          <label className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--muted)" }}>Skill or role</label>
          <input className="input mt-2" value={skill} onChange={(event) => setSkill(event.target.value)} placeholder="e.g. Generative AI" />
        </div>
        <div>
          <label className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--muted)" }}>Location</label>
          <input className="input mt-2" value={location} onChange={(event) => setLocation(event.target.value)} placeholder="India" />
        </div>
        <div>
          <label className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--muted)" }}>Employment type</label>
          <select className="input mt-2" value={employmentType} onChange={(event) => setEmploymentType(event.target.value)}>
            <option value="">Any</option>
            <option value="FULLTIME">Full time</option>
            <option value="INTERN">Internship</option>
            <option value="CONTRACTOR">Contract</option>
            <option value="PARTTIME">Part time</option>
          </select>
        </div>
        <div>
          <label className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--muted)" }}>Experience</label>
          <select className="input mt-2" value={experienceLevel} onChange={(event) => setExperienceLevel(event.target.value)}>
            <option value="">Any</option>
            <option value="no_experience">No experience</option>
            <option value="under_3_years_experience">Under 3 years</option>
            <option value="more_than_3_years_experience">3+ years</option>
          </select>
        </div>
        <div className="xl:col-span-5">
          <button className="btn btn-primary" type="submit" disabled={loading || !skill.trim()}>
            {loading ? <Loader2 size={16} className="animate-spin" /> : <Search size={16} />} Search live jobs
          </button>
        </div>
      </form>

      {error && <div className="alert-error">{error}</div>}

      {result && (
        <div className="flex flex-wrap items-center gap-3">
          <span className={`chip ${sourceClass}`}>{result.source}</span>
          <span className="text-sm" style={{ color: "var(--muted)" }}>{result.results.length} jobs for “{result.skill}” in {result.location}</span>
        </div>
      )}

      {result?.error && <div className="alert-warning">{result.error}</div>}

      <div className="grid md:grid-cols-2 gap-4">
        {result?.results.map((job) => (
          <article key={job.apply_link || `${job.title}-${job.company}`} className="panel p-5 flex flex-col gap-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h2 className="font-bold">{job.title}</h2>
                <div className="text-sm mt-1" style={{ color: "var(--muted)" }}>{job.company} · {job.location}</div>
              </div>
              <span className="chip"><Briefcase size={12} /> {job.employment_type || "Role"}</span>
            </div>
            {job.description && <p className="text-sm leading-6 line-clamp-4" style={{ color: "var(--muted)" }}>{job.description}</p>}
            <div className="flex flex-wrap items-center gap-2 mt-auto">
              {job.apply_link && (
                <a className="btn btn-primary text-sm" href={job.apply_link} target="_blank" rel="noopener noreferrer">
                  <ExternalLink size={14} /> Apply
                </a>
              )}
              <button className="btn text-sm" disabled={savedLinks.has(job.apply_link)} onClick={() => void saveJob(job)}>
                <BookmarkPlus size={14} /> {savedLinks.has(job.apply_link) ? "Saved" : "Save job"}
              </button>
            </div>
          </article>
        ))}
      </div>

      {result && result.results.length === 0 && !result.error && (
        <div className="empty-state"><Briefcase size={22} /><span className="text-sm">No jobs returned for these filters.</span></div>
      )}
    </div>
  );
}
