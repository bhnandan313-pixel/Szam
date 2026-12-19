import { useEffect, useState } from "react";
import { Database, Github, PlugZap, Loader2, Check, Link2 } from "lucide-react";
import {
  getProjectIntegrations, saveSupabase, testSupabase, pushGithub,
} from "../services/api";

export default function ProjectIntegrations({ projectId, open, onClose, onToast }) {
  const [tab, setTab] = useState("supabase");
  const [status, setStatus] = useState(null);
  const [url, setUrl] = useState("");
  const [anon, setAnon] = useState("");
  const [repoName, setRepoName] = useState("");
  const [isPrivate, setIsPrivate] = useState(false);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  useEffect(() => {
    if (!open) return;
    setError(null); setSuccess(null);
    getProjectIntegrations(projectId).then((d) => {
      setStatus(d.integrations);
      setUrl(d.integrations?.supabase?.url || "");
      setRepoName(d.integrations?.github?.repo || "");
    }).catch((e) => setError(e.message));
  }, [open, projectId]);

  if (!open) return null;

  const testDB = async () => {
    setBusy("test"); setError(null);
    try { const r = await testSupabase(projectId, url, anon); r.ok ? setSuccess(r.message) : setError(r.message); }
    catch (e) { setError(e.message); }
    finally { setBusy(""); }
  };

  const connectDB = async (e) => {
    e.preventDefault(); setBusy("connect"); setError(null);
    try {
      const r = await saveSupabase(projectId, url, anon);
      setStatus(r.integrations); setSuccess(r.message); setAnon("");
      onToast?.("Supabase connected — src/lib/supabase.js was added");
    } catch (e) { setError(e.message); }
    finally { setBusy(""); }
  };

  const push = async (e) => {
    e.prevent?.(); setBusy("push"); setError(null);
    try {
      const r = await pushGithub(projectId, repoName, isPrivate);
      setSuccess(r.message); setStatus((s) => ({ ...s, github: { connected: true, repo: r.full_name, url: r.repo_url } }));
      onToast?.(`Pushed to GitHub: ${r.full_name}`);
    } catch (e) { setError(e.message); }
    finally { setBusy(""); }
  };

  return (
    <div className="modal-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div className="integration-modal">
        <header><div><span className="kicker">PROJECT INTEGRATIONS</span><h2>Connect & ship</h2></div><button className="icon-btn" onClick={onClose}>✕</button></header>
        <nav className="seg integration-tabs"><button className={tab === "supabase" ? "active" : ""} onClick={() => setTab("supabase")}><Database size={15} /> Supabase</button><button className={tab === "github" ? "active" : ""} onClick={() => setTab("github")}><Github size={15} /> GitHub</button></nav>
        {(error || success) && <div className={error ? "settings-alert error" : "settings-alert success"}>{error || success}</div>}

        {tab === "supabase" ? (
          <div className="modal-section">
            <p>Connect a live database + auth backend. Szam encrypts the anon key and adds `src/lib/supabase.js` with Vite env variables.</p>
            <form onSubmit={connectDB}>
              <label>Project URL<input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://your-project.supabase.co" required /></label>
              <label>Anon / public key<input type="password" value={anon} onChange={(e) => setAnon(e.target.value)} placeholder={status?.supabase?.anon_hint ? `Saved key ${status.supabase.anon_hint}` : "eyJhbGci…"} required={!status?.supabase?.configured} /></label>
              <div className="form-actions"><button type="button" className="btn-ghost" onClick={testDB} disabled={busy}><Link2 size={14} /> Test connection</button><button className="btn-black" disabled={busy}>{busy === "connect" ? <Loader2 size={14} className="spin" /> : <Database size={14} />} Connect Supabase</button></div>
            </form>
            {status?.supabase?.configured && <div className="connected-strip"><Check size={14} /> Configured for this project · {status.supabase.url}</div>}
          </div>
        ) : (
          <div className="modal-section">
            <p>Push the complete generated project directly to GitHub through the REST API. Connect a GitHub/Copilot token in Settings first.</p>
            <div className="github-status"><span className={`status-badge ${status?.github?.connected ? "connected" : ""}`}>{status?.github?.connected ? "GitHub connected" : "GitHub not connected"}</span>{status?.github?.url && <a href={status.github.url} target="_blank" rel="noreferrer">Open repo</a>}</div>
            <label>Repository name<input value={repoName} onChange={(e) => setRepoName(e.target.value)} placeholder="my-szam-app" /></label>
            <label className="check-row"><input type="checkbox" checked={isPrivate} onChange={(e) => setIsPrivate(e.target.checked)} /> Create / update as private</label>
            <div className="form-actions"><button className="btn-black" onClick={push} disabled={busy || !repoName.trim()}>{busy === "push" ? <Loader2 size={14} className="spin" /> : <Github size={14} />} Push to GitHub</button></div>
          </div>
        )}
      </div>
    </div>
  );
}
