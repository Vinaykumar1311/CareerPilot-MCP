import { lazy, Suspense, useEffect, useState } from "react";
import { Navigate, NavLink, Route, Routes, useLocation } from "react-router-dom";
import { Activity, Bookmark, Bot, Briefcase, Cpu, LayoutDashboard, Menu, Moon, Radar, Settings, Sparkles, Sun, X } from "lucide-react";
const DashboardPage = lazy(() => import("./pages/DashboardPage"));
const JobsPage = lazy(() => import("./pages/JobsPage"));
const McpPage = lazy(() => import("./pages/McpPage"));
const ResearchPage = lazy(() => import("./pages/ResearchPage"));
const SavedPage = lazy(() => import("./pages/SavedPage"));
const SettingsPage = lazy(() => import("./pages/SettingsPage"));

const navItems = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/research", label: "Career Research", icon: Bot },
  { to: "/jobs", label: "Live Jobs", icon: Briefcase },
  { to: "/mcp", label: "MCP Monitor", icon: Cpu },
  { to: "/saved", label: "Saved Jobs", icon: Bookmark },
  { to: "/settings", label: "Settings", icon: Settings },
];

function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <>
      <div className="flex items-center gap-3 px-2 py-3">
        <div className="w-10 h-10 rounded-2xl flex items-center justify-center bg-gradient-to-br from-indigo-500 via-violet-500 to-cyan-400 text-white shadow-lg">
          <Radar size={21} />
        </div>
        <div>
          <div className="font-extrabold tracking-tight text-lg whitespace-nowrap">CareerPilot</div>
          <div className="text-xs" style={{ color: "var(--muted)" }}>MCP career intelligence</div>
        </div>
      </div>
      <nav className="flex flex-col gap-1 mt-4">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink key={item.to} to={item.to} onClick={onNavigate} className={({ isActive }) => `sidebar-link ${isActive ? "active" : ""}`}>
              <Icon size={18} /> {item.label}
            </NavLink>
          );
        })}
      </nav>
      <div className="mt-auto panel p-4 aurora" style={{ boxShadow: "none" }}>
        <div className="flex items-center gap-2 font-semibold text-sm"><Sparkles size={16} /> Real tools</div>
        <p className="text-xs mt-1 leading-5" style={{ color: "var(--muted)" }}>
          Live job results, web research and MCP tools are labeled honestly. Nothing is simulated.
        </p>
      </div>
    </>
  );
}

export default function App() {
  const [dark, setDark] = useState(() => localStorage.getItem("careerpilot-theme") !== "light");
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("careerpilot-theme", dark ? "dark" : "light");
  }, [dark]);

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!menuOpen) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setMenuOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [menuOpen]);

  return (
    <div className="min-h-screen flex" style={{ background: "var(--bg)", color: "var(--text)" }}>
      <aside className="w-64 shrink-0 border-r p-4 hidden lg:flex flex-col gap-2" style={{ background: "var(--surface)", borderColor: "var(--border)" }}>
        <SidebarContent />
      </aside>

      {menuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation menu">
          <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" onClick={() => setMenuOpen(false)} />
          <aside className="absolute left-0 top-0 h-full w-72 max-w-[85vw] p-4 flex flex-col gap-2 shadow-2xl overflow-auto scroll-thin" style={{ background: "var(--surface)", borderRight: "1px solid var(--border)" }}>
            <button className="btn !p-2 absolute right-3 top-4" onClick={() => setMenuOpen(false)} aria-label="Close navigation"><X size={16} /></button>
            <SidebarContent onNavigate={() => setMenuOpen(false)} />
          </aside>
        </div>
      )}

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="h-16 px-4 lg:px-6 flex items-center justify-between gap-3 border-b" style={{ background: "var(--surface)", borderColor: "var(--border)" }}>
          <div className="flex items-center gap-2 min-w-0 lg:hidden">
            <button className="btn !p-2" onClick={() => setMenuOpen(true)} aria-label="Open navigation" aria-expanded={menuOpen}><Menu size={18} /></button>
            <div className="w-9 h-9 shrink-0 rounded-xl flex items-center justify-center bg-gradient-to-br from-indigo-500 via-violet-500 to-cyan-400 text-white"><Radar size={18} /></div>
            <span className="font-bold whitespace-nowrap truncate">CareerPilot</span>
          </div>
          <div className="hidden lg:flex items-center gap-2 text-sm" style={{ color: "var(--muted)" }}>
            <Activity size={15} style={{ color: "var(--accent-2)" }} /> Skill demand · Live jobs · MCP tools
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <div className="chip hidden sm:inline-flex"><Cpu size={13} /> MCP ready</div>
            <button className="btn !px-3" onClick={() => setDark((value) => !value)} aria-label="Toggle theme">
              {dark ? <Sun size={17} /> : <Moon size={17} />}
            </button>
          </div>
        </header>

        <main className="flex-1 min-h-0 overflow-auto scroll-thin">
          <Suspense fallback={<div className="p-6 text-sm" style={{ color: "var(--muted)" }}>Loading...</div>}>
            <Routes>
              <Route path="/" element={<Navigate to="/dashboard" replace />} />
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/research" element={<ResearchPage />} />
              <Route path="/jobs" element={<JobsPage />} />
              <Route path="/mcp" element={<McpPage />} />
              <Route path="/saved" element={<SavedPage />} />
              <Route path="/settings" element={<SettingsPage dark={dark} onToggleTheme={() => setDark((value) => !value)} />} />
              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
          </Suspense>
        </main>
      </div>
    </div>
  );
}
