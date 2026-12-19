import { useMemo, useRef } from "react";
import { FileCode, Hammer, Loader2, Save } from "lucide-react";

export default function CodePanel({
  files, selectedFile, code, dirty, saving, building,
  onSelect, onChange, onSave, onBuild,
}) {
  const areaRef = useRef(null);
  const gutterRef = useRef(null);

  const grouped = useMemo(() => {
    const map = new Map();
    for (const f of files) {
      const idx = f.lastIndexOf("/");
      const folder = idx >= 0 ? f.slice(0, idx) : "root";
      if (!map.has(folder)) map.set(folder, []);
      map.get(folder).push(f);
    }
    return [...map.entries()].sort((a, b) => {
      if (a[0] === "root") return -1;
      if (b[0] === "root") return 1;
      return a[0].localeCompare(b[0]);
    });
  }, [files]);

  const lineCount = code ? code.split("\n").length : 0;
  const gutter = Array.from({ length: lineCount }, (_, i) => i + 1).join("\n") + "\n";

  const syncScroll = () => {
    if (areaRef.current && gutterRef.current) {
      gutterRef.current.scrollTop = areaRef.current.scrollTop;
    }
  };

  if (files.length === 0) {
    return (
      <div className="preview-empty" style={{ background: "#fff" }}>
        <p>No files yet — generate an app first, then edit its code here.</p>
      </div>
    );
  }

  return (
    <div className="code-panel">
      <aside className="file-tree">
        {grouped.map(([folder, list]) => (
          <div key={folder}>
            <div className="folder">{folder}</div>
            {list.map((f) => (
              <button
                key={f}
                className={`file-item ${f === selectedFile ? "active" : ""}`}
                onClick={() => onSelect(f)}
                title={f}
              >
                <FileCode size={14} style={{ flexShrink: 0, color: "var(--muted)" }} />
                <span style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{f.split("/").pop()}</span>
              </button>
            ))}
          </div>
        ))}
      </aside>

      <div className="editor-wrap">
        <div className="editor-head">
          <span className="fname">
            {selectedFile || "No file selected"}{dirty ? <> <span className="dirty-dot" title="Unsaved changes" /></> : null}
          </span>
          <span style={{ display: "flex", gap: 8 }}>
            <button className="btn-ghost" onClick={onBuild} disabled={building} title="Rebuild the preview from the current code">
              {building ? <Loader2 size={14} className="spin" /> : <Hammer size={14} />} Rebuild
            </button>
            <button className="btn-black" onClick={onSave} disabled={!dirty || saving} style={{ padding: "7px 14px", fontSize: 13 }}>
              {saving ? <Loader2 size={14} className="spin" /> : <Save size={14} />} Save
            </button>
          </span>
        </div>
        <div className="editor-body">
          <div className="line-gutter" ref={gutterRef}>{gutter}</div>
          <textarea
            ref={areaRef}
            className="code-area"
            value={code}
            onScroll={syncScroll}
            onChange={(e) => onChange(e.target.value)}
            onKeyDown={(e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); onSave(); } }}
            spellCheck={false}
            placeholder="// Select a file to edit"
          />
        </div>
      </div>
    </div>
  );
}
