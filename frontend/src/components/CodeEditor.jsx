import { useEffect, useState, useRef } from "react";

function CodeEditor({ code = "", onChange, fileName = "App.jsx" }) {
  const [value, setValue] = useState(code);
  const [saveStatus, setSaveStatus] = useState("synced"); // "synced", "saving", "unsaved"
  const saveTimeoutRef = useRef(null);

  useEffect(() => {
    setValue(code);
    setSaveStatus("synced");
  }, [code, fileName]);

  const handleChange = (e) => {
    const newCode = e.target.value;
    setValue(newCode);
    setSaveStatus("saving");

    if (saveTimeoutRef.current) {
      clearTimeout(saveTimeoutRef.current);
    }

    saveTimeoutRef.current = setTimeout(() => {
      onChange?.(newCode);
      setSaveStatus("synced");
    }, 500);
  };

  const getLanguage = (file) => {
    if (file.endsWith(".jsx")) return "React JSX";
    if (file.endsWith(".js")) return "JavaScript";
    if (file.endsWith(".css")) return "CSS";
    if (file.endsWith(".json")) return "JSON";
    if (file.endsWith(".html")) return "HTML";
    return "Plain Text";
  };

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <div style={styles.fileDetails}>
          <span style={styles.fileName}>{fileName}</span>
          <span style={styles.languageBadge}>{getLanguage(fileName)}</span>
        </div>

        <div style={styles.statusSection}>
          <span
            style={{
              ...styles.statusDot,
              background: saveStatus === "synced" ? "#22c55e" : "#f59e0b",
            }}
          />
          <span style={styles.statusText}>
            {saveStatus === "synced" ? "Saved to disk" : "Saving..."}
          </span>
        </div>
      </div>

      <div style={styles.editorWrapper}>
        <textarea
          value={value}
          onChange={handleChange}
          spellCheck={false}
          style={styles.editor}
          placeholder="// Code will appear here when generated or opened..."
        />
      </div>
    </div>
  );
}

const styles = {
  container: {
    display: "flex",
    flexDirection: "column",
    height: "100%",
    background: "#0b1120",
    color: "#e5e7eb",
  },

  header: {
    height: "38px",
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "0 14px",
    background: "#090d16",
    borderBottom: "1px solid #1e293b",
  },

  fileDetails: {
    display: "flex",
    alignItems: "center",
    gap: "10px",
  },

  fileName: {
    fontSize: "12px",
    fontWeight: "600",
    color: "#f1f5f9",
  },

  languageBadge: {
    fontSize: "10px",
    color: "#94a3b8",
    background: "rgba(148, 163, 184, 0.1)",
    padding: "2px 6px",
    borderRadius: "4px",
  },

  statusSection: {
    display: "flex",
    alignItems: "center",
    gap: "6px",
  },

  statusDot: {
    width: "6px",
    height: "6px",
    borderRadius: "50%",
  },

  statusText: {
    fontSize: "11px",
    color: "#94a3b8",
  },

  editorWrapper: {
    flex: 1,
    position: "relative",
  },

  editor: {
    width: "100%",
    height: "100%",
    boxSizing: "border-box",
    resize: "none",
    border: "none",
    outline: "none",
    background: "#0b1120",
    color: "#f1f5f9",
    padding: "16px",
    fontFamily: "'JetBrains Mono', 'Fira Code', Consolas, Monaco, monospace",
    fontSize: "13px",
    lineHeight: "1.6",
    tabSize: 2,
  },
};

export default CodeEditor;