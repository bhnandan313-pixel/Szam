import { useEffect, useRef, useState } from "react";
import { ArrowUp, Check, Loader2 } from "lucide-react";

const AGENT_ORDER = [
  ["planner", "Planning your app"],
  ["coder", "Generating code"],
  ["reviewer", "Reviewing the code"],
  ["tester", "Building the preview"],
];

export function stepsFromEvents(events = []) {
  const byAgent = {};
  for (const ev of events) {
    if (!AGENT_ORDER.some(([key]) => key === ev.agent)) continue;
    byAgent[ev.agent] = ev;
  }
  return AGENT_ORDER.map(([key, label]) => {
    const ev = byAgent[key];
    return {
      agent: key,
      label,
      status: ev?.status || "waiting",
      message: ev?.message || "",
    };
  });
}

function StepRow({ label, status, message }) {
  const icon =
    status === "completed" ? <Check size={12} strokeWidth={3} /> :
    status === "running" ? <Loader2 size={13} className="spin" /> :
    status === "error" || status === "failed" ? "✕" :
    <span style={{ width: 7, height: 7, borderRadius: "50%", background: "#d6d3d1", display: "inline-block" }} />;
  const errorish = status === "error" || status === "failed";
  return (
    <div className={`step-row ${status === "completed" ? "done" : ""} ${errorish ? "error" : ""} ${status === "running" ? "running" : ""}`}>
      <span className="step-icon">{icon}</span>
      <span>
        <b style={{ fontWeight: 600 }}>{label}</b>
        {message ? <span> — {message}</span> : status === "completed" ? <span> — done</span> : null}
      </span>
    </div>
  );
}

export default function ChatPanel({ messages, loading, liveSteps, onSend }) {
  const [input, setInput] = useState("");
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading, liveSteps]);

  const send = () => {
    const value = input.trim();
    if (!value || loading) return;
    onSend(value);
    setInput("");
  };

  return (
    <div className="chat-panel">
      <div className="chat-messages">
        {messages.length === 0 && !loading && (
          <div className="msg ai">Describe what you’d like to build and I’ll create it for you — code, preview and all.</div>
        )}
        {messages.map((m) => (
          <div key={m.id} style={{ display: "contents" }}>
            <div className={`msg ${m.role === "user" ? "user" : "ai"}`}>{m.text}</div>
            {m.role === "assistant" && m.steps?.length > 0 && (
              <div className="steps">
                {stepsFromEvents(m.steps).map((s) => (
                  <StepRow key={s.agent} {...s} />
                ))}
              </div>
            )}
          </div>
        ))}
        {loading && liveSteps?.length > 0 && (
          <div className="steps">
            {liveSteps.map((s) => (
              <StepRow key={s.agent} {...s} />
            ))}
          </div>
        )}
        <div ref={endRef} />
      </div>

      <div className="chat-input-wrap">
        <div className="chat-box">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }}
            placeholder={loading ? "Szam is building…" : "Ask Szam to build or change something…"}
            disabled={loading}
          />
          <div className="row">
            <span className="chat-hint">↵ send · Shift+↵ new line</span>
            <button className="send-btn" onClick={send} disabled={loading || !input.trim()} title="Send">
              <ArrowUp size={17} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
