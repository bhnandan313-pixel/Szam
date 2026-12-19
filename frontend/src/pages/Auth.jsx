import { useState } from "react";
import { Loader2, Sparkles } from "lucide-react";
import { login, register } from "../services/api";
import { goHome } from "../App";

export default function Auth({ mode = "login" }) {
  const isSignup = mode === "signup";
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      if (isSignup) await register(name, email, password);
      else await login(email, password);
      goHome();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-wrap">
      <a className="brand" href="#/" style={{ textDecoration: "none" }}>
        <span className="brand-mark"><Sparkles size={17} /></span> Szam
      </a>
      <div className="auth-card">
        <h1>{isSignup ? "Create your account" : "Welcome back"}</h1>
        <p className="auth-sub">
          {isSignup ? "Start building apps with AI — 100 free credits, no card required." : "Log in to build, publish and manage your apps."}
        </p>
        <form onSubmit={submit} className="auth-form">
          {isSignup && (
            <label>
              Name
              <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" autoComplete="name" />
            </label>
          )}
          <label>
            Email
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" autoComplete="email" required />
          </label>
          <label>
            Password
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="••••••••" autoComplete={isSignup ? "new-password" : "current-password"} required />
          </label>
          {error && <div className="form-error">{error}</div>}
          <button className="btn-black auth-submit" disabled={busy}>
            {busy ? <Loader2 size={16} className="spin" /> : null}
            {isSignup ? "Create account" : "Log in"}
          </button>
        </form>
        <p className="auth-switch">
          {isSignup ? (
            <>Already have an account? <a href="#/login">Log in</a></>
          ) : (
            <>New to Szam? <a href="#/signup">Create an account</a></>
          )}
        </p>
      </div>
    </div>
  );
}
