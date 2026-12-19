import { Lock, Sparkles } from "lucide-react";

export default function PreviewPanel({ previewUrl, hasPreview, device, displayUrl }) {
  if (!hasPreview) {
    return (
      <div className="preview-empty">
        <div className="big-icon"><Sparkles size={28} /></div>
        <p style={{ fontWeight: 600, color: "var(--text)" }}>Your preview will appear here</p>
        <p>Describe your app in the chat and Szam will build it live.</p>
      </div>
    );
  }

  return (
    <div className="preview-panel" style={{ flex: 1 }}>
      <div className="browser-bar">
        <span className="url-pill"><Lock size={12} /> {displayUrl}</span>
      </div>
      <div className="preview-canvas">
        <div className={`preview-frame ${device === "mobile" ? "mobile" : ""}`}>
          <iframe key={previewUrl} title="App preview" src={previewUrl} sandbox="allow-scripts allow-same-origin allow-forms" />
        </div>
      </div>
    </div>
  );
}
