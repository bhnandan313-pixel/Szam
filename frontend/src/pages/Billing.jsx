import { useEffect, useState } from "react";
import { ArrowLeft, Check, Loader2, Zap } from "lucide-react";
import { getUsage, upgradePlan } from "../services/api";

export default function Billing({ onBack }) {
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  const load = () => getUsage().then(setData).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  const upgrade = async (plan) => {
    setBusy(plan.id); setError(null); setSuccess(null);
    try {
      const r = await upgradePlan(plan.id);
      setSuccess(r.message);
      await load();
    } catch (e) { setError(e.message); }
    finally { setBusy(""); }
  };

  const current = data?.user?.plan || "free";

  return (
    <div className="settings-page billing-page">
      <header className="settings-head">
        <button className="icon-btn" onClick={onBack} title="Back"><ArrowLeft size={18} /></button>
        <h1>Plans & billing</h1>
      </header>
      <main className="billing-wrap">
        <div className="billing-heading"><span className="kicker">SZAM CLOUD</span><h2>Choose the plan that fits.</h2><p>Mock checkout is enabled in this build — no real card charges. Upgrade grants credits instantly; connect Stripe for production payments.</p></div>
        {(error || success) && <div className={error ? "settings-alert error" : "settings-alert success"}>{error || success}</div>}
        <div className="plan-grid">
          {(data?.plans || []).map((p) => (
            <article className={`plan-card ${p.id === "pro" ? "featured" : ""}`} key={p.id}>
              {p.id === "pro" && <span className="plan-badge">Most popular</span>}
              <h3>{p.name}</h3>
              <p className="plan-tag">{p.tagline}</p>
              <div className="plan-price">{p.price_monthly === 0 ? "Free" : <>${p.price_monthly}<small>/month</small></>}</div>
              <ul>{p.features.map((f) => <li key={f}><Check size={14} />{f}</li>)}</ul>
              <button className={p.id === current ? "btn-ghost plan-btn" : "btn-black plan-btn"} disabled={busy || p.id === current} onClick={() => upgrade(p)}>
                {busy === p.id ? <Loader2 size={15} className="spin" /> : p.id === current ? <><Check size={14} /> Current plan</> : <><Zap size={14} /> {p.price_monthly === 0 ? "Reset to free" : `Upgrade to ${p.name}`}</>}
              </button>
            </article>
          ))}
        </div>
        {data?.user && <div className="balance-strip"><span><b>{data.user.credits}</b> credits remaining</span><span><b>{data.user.plan}</b> plan</span></div>}
      </main>
    </div>
  );
}
