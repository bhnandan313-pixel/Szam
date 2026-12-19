import { useEffect, useState } from "react";
import {
  ArrowLeft, Check, Github, KeyRound, Link2, Loader2, PlugZap,
  Plus, Trash2,
} from "lucide-react";
import {
  listKeys, addKey, deleteKey, setDefaultKey, testKey,
  getIntegrationsStatus, connectCopilotToken, disconnectCopilot,
  copilotDeviceStart, copilotDevicePoll, connectGithubToken, disconnectGithub,
  getUsage,
} from "../services/api";

function TabBtn({ active, icon: Icon, label, onClick }) {
  return <button className={`settings-tab ${active ? "active" : ""}`} onClick={onClick}><Icon size={16} />{label}</button>;
}

export default function Settings({ tab = "account", onBack }) {
  const [active, setActive] = useState(tab);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  const [keys, setKeys] = useState([]);
  const [providers, setProviders] = useState(["deepseek", "groq", "gemini", "openrouter", "openai", "copilot", "ollama"]);
  const [keyForm, setKeyForm] = useState({ provider: "groq", api_key: "", model: "", label: "", is_default: true });

  const [integrations, setIntegrations] = useState(null);
  const [copilotToken, setCopilotToken] = useState("");
  const [githubToken, setGithubToken] = useState("");
  const [device, setDevice] = useState(null);
  const [deviceStatus, setDeviceStatus] = useState("");

  const [usage, setUsage] = useState(null);

  const flash = (text) => { setSuccess(text); window.setTimeout(() => setSuccess(null), 3500); };

  useEffect(() => {
    listKeys().then((d) => { setKeys(d.keys || []); setProviders(d.providers || providers); }).catch((e) => setError(e.message));
    getIntegrationsStatus().then((d) => setIntegrations(d)).catch(() => setIntegrations(null));
    getUsage().then(setUsage).catch(() => setUsage(null));
  }, []);

  const saveKey = async (e) => {
    e.preventDefault();
    setBusy(true); setError(null);
    try {
      await addKey(keyForm);
      const d = await listKeys(); setKeys(d.keys || []);
      setKeyForm({ provider: "groq", api_key: "", model: "", label: "", is_default: true });
      flash("API key saved securely");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };

  const testApiKey = async () => {
    setBusy(true); setError(null);
    try {
      const r = await testKey({ provider: keyForm.provider, api_key: keyForm.api_key, model: keyForm.model });
      if (r.ok) flash(`Connection works (${r.latency_ms} ms)`);
      else setError(r.message);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };

  const removeKey = async (id) => {
    if (!window.confirm("Remove this API key?")) return;
    try { await deleteKey(id); setKeys((prev) => prev.filter((k) => k.id !== id)); flash("API key removed"); }
    catch (err) { setError(err.message); }
  };

  const makeDefault = async (id) => {
    try { await setDefaultKey(id); const d = await listKeys(); setKeys(d.keys || []); flash("Default key updated"); }
    catch (err) { setError(err.message); }
  };

  const connectCopilotManual = async (e) => {
    e.preventDefault(); setBusy(true); setError(null);
    try {
      const r = await connectCopilotToken(copilotToken);
      setCopilotToken(""); setIntegrations(await getIntegrationsStatus()); flash(r.message);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };

  const startDeviceFlow = async () => {
    setBusy(true); setError(null); setDeviceStatus("");
    try {
      const r = await copilotDeviceStart();
      setDevice(r); setDeviceStatus("Authorise Szam on GitHub, then keep this page open.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };

  useEffect(() => {
    if (!device?.pending_id) return undefined;
    let stopped = false;
    let timer = null;
    const interval = (device.interval || 5) * 1000;

    const poll = async () => {
      try {
        const r = await copilotDevicePoll(device.pending_id);
        if (stopped) return;
        if (r.status === "authorized") {
          setDevice(null); setDeviceStatus(""); setIntegrations(await getIntegrationsStatus()); flash(r.message);
          return;
        }
        if (r.status === "pending" || r.status === "slow_down") {
          setDeviceStatus(r.message || "Waiting for GitHub authorisation…");
        }
      } catch (err) {
        setDeviceStatus(err.message);
        if (err.status === 400) setDevice(null);
        else setTimeout(poll, interval * 2);
        return;
      }
      timer = setTimeout(poll, interval);
    };

    timer = setTimeout(poll, interval);
    return () => { stopped = true; if (timer) clearTimeout(timer); };
  }, [device]);

  const connectGithub = async (e) => {
    e.preventDefault(); setBusy(true); setError(null);
    try {
      const r = await connectGithubToken(githubToken); setGithubToken("");
      setIntegrations(await getIntegrationsStatus()); flash(r.message);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };

  const disconnect = async (kind) => {
    try {
      if (kind === "copilot") await disconnectCopilot();
      else await disconnectGithub();
      setIntegrations(await getIntegrationsStatus()); flash(`${kind === "copilot" ? "Copilot" : "GitHub"} disconnected`);
    } catch (err) { setError(err.message); }
  };

  return (
    <div className="settings-page">
      <header className="settings-head">
        <button className="icon-btn" onClick={onBack} title="Back"><ArrowLeft size={18} /></button>
        <h1>Settings</h1>
      </header>
      <div className="settings-layout">
        <aside className="settings-nav">
          <TabBtn active={active === "account"} icon={Link2} label="Account & usage" onClick={() => setActive("account")} />
          <TabBtn active={active === "keys"} icon={KeyRound} label="API keys" onClick={() => setActive("keys")} />
          <TabBtn active={active === "integrations"} icon={PlugZap} label="Integrations" onClick={() => setActive("integrations")} />
        </aside>
        <main className="settings-body">
          {(error || success) && <div className={error ? "settings-alert error" : "settings-alert success"}>{error || success}</div>}

          {active === "account" && (
            <section>
              <h2>Account & usage</h2>
              <p className="settings-desc">Your plan and generation credit activity.</p>
              <div className="usage-card">
                <div><span className="kicker">Current plan</span><h3>{usage?.user?.plan || "free"}</h3></div>
                <div><span className="kicker">Credits remaining</span><h3>{usage?.user?.credits ?? "—"}</h3></div>
              </div>
              <h3 className="subhead">Recent activity</h3>
              <div className="activity-list">
                {(usage?.usage || []).length === 0 ? <p className="muted">No usage yet.</p> : usage.usage.map((u) => (
                  <div className="activity-row" key={u.id}>
                    <span>{u.action}</span><span className="muted">{u.detail}</span>
                    <b className={u.credits < 0 ? "negative" : "positive"}>{u.credits > 0 ? "+" : ""}{u.credits} credits</b>
                  </div>
                ))}
              </div>
            </section>
          )}

          {active === "keys" && (
            <section>
              <h2>API keys</h2>
              <p className="settings-desc">Bring your own AI provider key. Keys are encrypted in SQLite and only the final 4 characters are displayed.</p>

              <form className="key-form" onSubmit={saveKey}>
                <div className="form-grid">
                  <label>Provider<select value={keyForm.provider} onChange={(e) => setKeyForm({ ...keyForm, provider: e.target.value })}>{providers.map((p) => <option key={p} value={p}>{p}</option>)}</select></label>
                  <label>{keyForm.provider === "ollama" ? "Server / label (optional)" : "API key"}<input type={keyForm.provider === "ollama" ? "text" : "password"} value={keyForm.api_key} onChange={(e) => setKeyForm({ ...keyForm, api_key: e.target.value })} placeholder={keyForm.provider === "ollama" ? "local" : "Paste provider API key"} required={keyForm.provider !== "ollama"} /></label>
                  <label>Model (optional)<input value={keyForm.model} onChange={(e) => setKeyForm({ ...keyForm, model: e.target.value })} placeholder="Provider model id" /></label>
                  <label>Label (optional)<input value={keyForm.label} onChange={(e) => setKeyForm({ ...keyForm, label: e.target.value })} placeholder="My Groq key" /></label>
                </div>
                <label className="check-row"><input type="checkbox" checked={keyForm.is_default} onChange={(e) => setKeyForm({ ...keyForm, is_default: e.target.checked })} /> Make default for generations</label>
                <div className="form-actions">
                  <button type="button" className="btn-ghost" onClick={testApiKey} disabled={busy}>{busy ? <Loader2 size={14} className="spin" /> : <PlugZap size={14} />} Test</button>
                  <button className="btn-black" disabled={busy}>{busy ? <Loader2 size={14} className="spin" /> : <Plus size={14} />} Save key</button>
                </div>
              </form>

              <h3 className="subhead">Saved providers</h3>
              <div className="key-list">
                {keys.length === 0 ? <p className="muted">No API keys yet — env keys or template mode will be used.</p> : keys.map((k) => (
                  <div className="key-row" key={k.id}>
                    <div className="key-provider"><span className="provider-logo">{k.provider.slice(0, 2).toUpperCase()}</span><span><b>{k.provider}</b><small>{k.hint || "Key saved securely"}{k.model ? ` · ${k.model}` : ""}</small></span></div>
                    <span className={`key-default ${k.is_default ? "yes" : ""}`}>{k.is_default ? "Default" : ""}</span>
                    {!k.is_default && <button className="btn-ghost" onClick={() => makeDefault(k.id)}>Make default</button>}
                    <button className="icon-btn" onClick={() => removeKey(k.id)} title="Delete key"><Trash2 size={16} /></button>
                  </div>
                ))}
              </div>
            </section>
          )}

          {active === "integrations" && (
            <section>
              <h2>Integrations</h2>
              <p className="settings-desc">Connect AI and developer tools to Szam.</p>

              <div className="integration-card">
                <div className="integration-head"><span className="integration-logo copilot"><Github size={19} /></span><div><h3>GitHub Copilot</h3><p>Use Copilot to generate and review app code.</p></div><span className={`status-badge ${integrations?.copilot?.connected ? "connected" : ""}`}>{integrations?.copilot?.connected ? "Connected" : "Not connected"}</span></div>
                {integrations?.copilot?.connected ? (
                  <div className="integration-actions"><span className="muted">{integrations.copilot.hint}</span><button className="btn-ghost" onClick={() => disconnect("copilot")}>Disconnect</button></div>
                ) : (
                  <>
                    {integrations?.copilot?.device_flow_available && (
                      <div className="device-box">
                        {device ? (
                          <><p>Enter this code on GitHub:</p><code className="device-code">{device.user_code}</code><a className="btn-black" href={device.verification_uri} target="_blank" rel="noreferrer">Open GitHub {device.verification_uri?.includes("device") ? "device page" : ""}</a><p className="muted">{deviceStatus}</p></>
                        ) : (
                          <button className="btn-black" onClick={startDeviceFlow} disabled={busy}>{busy ? <Loader2 size={14} className="spin" /> : <Github size={15} />} Connect with GitHub</button>
                        )}
                      </div>
                    )}
                    <form className="integration-form" onSubmit={connectCopilotManual}>
                      <input type="password" value={copilotToken} onChange={(e) => setCopilotToken(e.target.value)} placeholder="GitHub personal/Copilot token (ghp_… or github_pat_…)" required />
                      <button className="btn-ghost" disabled={busy}>Connect token</button>
                    </form>
                  </>
                )}
              </div>

              <div className="integration-card">
                <div className="integration-head"><span className="integration-logo github"><Github size={19} /></span><div><h3>GitHub</h3><p>Push generated projects to a repository in one click.</p></div><span className={`status-badge ${integrations?.github?.connected ? "connected" : ""}`}>{integrations?.github?.connected ? "Connected" : "Not connected"}</span></div>
                {integrations?.github?.connected ? (
                  <div className="integration-actions"><span className="muted">{integrations.github.hint || "GitHub account/token connected"}</span><button className="btn-ghost" onClick={() => disconnect("github")}>Disconnect</button></div>
                ) : (
                  <form className="integration-form" onSubmit={connectGithub}>
                    <input type="password" value={githubToken} onChange={(e) => setGithubToken(e.target.value)} placeholder="GitHub personal access token (repo scope)" required />
                    <button className="btn-ghost" disabled={busy}>Connect GitHub</button>
                  </form>
                )}
              </div>
            </section>
          )}
        </main>
      </div>
    </div>
  );
}
