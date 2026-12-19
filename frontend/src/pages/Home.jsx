import { useEffect, useState } from "react";
import { ArrowUp, Plus, Sparkles, Trash2, Zap, Clock, Settings, User } from "lucide-react";
import { listProjects, deleteProject, runAgent, getTemplates, getHealth, getMe, getToken, logout } from "../services/api";
import { goProject } from "../App";

const FALLBACK_TEMPLATES = [
  { title: "🍔 Restaurant Website", prompt: "Create a beautiful restaurant website with a menu, chef specials and a table reservation form" },
  { title: "🛍️ Online Store", prompt: "Build an online store for handmade products with product grid, categories and a working cart" },
  { title: "💼 Portfolio", prompt: "Design a developer portfolio with projects showcase, skills and a contact form" },
  { title: "✅ Todo App", prompt: "Create a todo list app with categories, filters and progress tracking" },
  { title: "🚀 SaaS Landing Page", prompt: "Build a SaaS landing page with features, pricing tiers with monthly/yearly toggle and FAQ" },
  { title: "📊 Admin Dashboard", prompt: "Create an analytics dashboard with stat cards, a chart and a customers table" },
];

const GRADIENTS = [
  "linear-gradient(135deg,#6366f1,#a855f7)",
  "linear-gradient(135deg,#0ea5e9,#22d3ee)",
  "linear-gradient(135deg,#f59e0b,#ef4444)",
  "linear-gradient(135deg,#10b981,#84cc16)",
  "linear-gradient(135deg,#ec4899,#f43f5e)",
  "linear-gradient(135deg,#111827,#57534e)",
];

function timeAgo(ts) {
  if (!ts) return "";
  const diff = Date.now() / 1000 - ts;
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

export default function Home() {
  const [projects, setProjects] = useState([]);
  const [templates, setTemplates] = useState(FALLBACK_TEMPLATES);
  const [health, setHealth] = useState(null);
  const [prompt, setPrompt] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [user, setUser] = useState(null);

  const load = async () => {
    try {
      const data = await listProjects();
      setProjects(data.projects || []);
    } catch {
      setProjects([]);
    }
  };

  useEffect(() => {
    load();
    getTemplates().then((d) => { if (d.templates?.length) setTemplates(d.templates); }).catch(() => {});
    getHealth().then(setHealth).catch(() => setHealth({ status: "offline" }));
    getMe().then((d) => setUser(d.user)).catch(() => setUser(null));
  }, []);

  const submit = async (text) => {
    const value = (text ?? prompt).trim();
    if (!value || busy) return;
    setBusy(true);
    setError(null);
    try {
      const res = await runAgent(null, value);
      goProject(res.project_id);
    } catch (e) {
      setError(`Could not reach the builder backend (${e.message}). Make sure the Flask server is running on port 5000 — see the README for setup.`);
      setBusy(false);
    }
  };

  const remove = async (e, id) => {
    e.stopPropagation();
    if (!window.confirm("Delete this project? This cannot be undone.")) return;
    try {
      await deleteProject(id);
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const online = health && health.status === "ok";

  return (
    <div>
      <header className="topnav">
        <a className="brand" href="#/" style={{ textDecoration: "none" }}>
          <span className="brand-mark"><Sparkles size={17} /></span> Szam
        </a>
        <div className="nav-actions">
          <span className="pill" title={health ? `${health.llm_provider || ""} ${health.llm_model || ""}` : ""}>
            <span className={`dot ${online ? "green" : "red"}`} />
            {online ? `AI ${health.llm_configured ? health.llm_provider : "(template mode)"}` : "Backend offline"}
          </span>
          <a className="pill" href="#/billing" style={{ textDecoration: "none" }}><Zap size={13} /> {user?.credits ?? 100} credits</a>
          <a className="icon-btn" href="#/settings" title="Settings"><Settings size={17} /></a>
          {getToken() && user ? (
            <button className="avatar" title={`Log out ${user.email}`} onClick={async () => { await logout(); setUser(null); window.location.hash = "#/login"; }}>{(user.name || user.email || "U").slice(0, 1).toUpperCase()}</button>
          ) : (
            <a className="btn-ghost" href="#/login" style={{ textDecoration: "none", padding: "7px 12px" }}><User size={14} /> Log in</a>
          )}
        </div>
      </header>

      <main className="home-wrap">
        <section className="hero">
          <h1>What will you build today?</h1>
          <p>Describe your idea and Szam’s AI agents will plan, code, review and build a working app — with a live preview you can publish.</p>
          <div className="prompt-card">
            <textarea
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submit(); } }}
              placeholder="Ask Szam to build an app — e.g. “a coffee shop website with menu and reservations”…"
            />
            <div className="prompt-bar">
              <div className="left">
                <button className="icon-btn" title="Tip: pick a template below" onClick={() => document.querySelector(".chips")?.scrollIntoView({ behavior: "smooth" })}>
                  <Plus size={18} />
                </button>
                <select className="model-select" defaultValue="szam-1" aria-label="Model">
                  <option value="szam-1">Szam-1.0</option>
                </select>
              </div>
              <button className="send-btn" onClick={() => submit()} disabled={busy || !prompt.trim()} title="Build it">
                <ArrowUp size={18} />
              </button>
            </div>
          </div>
          <div className="chips">
            {templates.map((t) => (
              <button key={t.title} className="chip" disabled={busy} onClick={() => submit(t.prompt)}>{t.title}</button>
            ))}
          </div>
          {busy && <p style={{ marginTop: 14, color: "var(--muted)", fontSize: 13 }}>Starting your project…</p>}
          {error && <div className="alert-bar" style={{ maxWidth: 720, margin: "16px auto 0", textAlign: "left" }}>{error}</div>}
        </section>

        <div className="section-head">
          <h2>Your Projects</h2>
          <span>{projects.length} project{projects.length === 1 ? "" : "s"}</span>
        </div>

        {projects.length === 0 ? (
          <div className="empty-state">
            <p style={{ fontWeight: 600, color: "var(--text)", marginBottom: 6 }}>No projects yet</p>
            <p>Type an idea above (or tap a template) and your first app will appear here.</p>
          </div>
        ) : (
          <div className="project-grid">
            {projects.map((p, i) => (
              <article key={p.id} className="project-card" onClick={() => goProject(p.id)}>
                <div className="project-thumb" style={{ background: GRADIENTS[i % GRADIENTS.length] }}>
                  {(p.name || "?").slice(0, 1)}
                </div>
                <div className="project-meta">
                  <div style={{ minWidth: 0 }}>
                    <h3>{p.name}</h3>
                    <p><Clock size={11} style={{ verticalAlign: -1 }} /> {timeAgo(p.updated_at)}{p.published ? " · Published" : ""}</p>
                  </div>
                  <button className="icon-btn" title="Delete project" onClick={(e) => remove(e, p.id)}>
                    <Trash2 size={16} />
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}

        <p className="home-footer">Szam · AI app builder — describe it, preview it, publish it.</p>
      </main>
    </div>
  );
}
