function FileExplorer({ files = [], onSelect, selectedFile }) {
  const handleSelect = (file) => {
    onSelect?.(file);
  };

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <span style={styles.headerTitle}>EXPLORER</span>
        <span style={styles.fileCountBadge}>{files.length}</span>
      </div>

      <div style={styles.projectSection}>
        <span style={styles.arrow}>▾</span>
        <span style={styles.projectTitle}>workspace</span>
      </div>

      <div style={styles.fileList}>
        {files.length === 0 ? (
          <div style={styles.emptyState}>
            <span>No files yet.</span>
            <span style={styles.emptySubtext}>Submit a prompt in chat to generate your project.</span>
          </div>
        ) : (
          files.map((file) => {
            const fileName = file.split("/").pop();
            const isSelected = selectedFile === file;

            return (
              <button
                key={file}
                onClick={() => handleSelect(file)}
                style={{
                  ...styles.fileButton,
                  background: isSelected ? "#1e293b" : "transparent",
                  borderLeft: isSelected ? "2px solid #38bdf8" : "2px solid transparent",
                }}
              >
                <span style={getFileIconStyle(fileName)}>
                  {getFileIconText(fileName)}
                </span>
                <span
                  style={{
                    ...styles.fileName,
                    color: isSelected ? "#ffffff" : "#cbd5e1",
                    fontWeight: isSelected ? "600" : "400",
                  }}
                >
                  {file}
                </span>
              </button>
            );
          })
        )}
      </div>
    </div>
  );
}

function getFileIconText(fileName) {
  if (fileName.endsWith(".jsx")) return "JSX";
  if (fileName.endsWith(".js")) return "JS";
  if (fileName.endsWith(".css")) return "#";
  if (fileName.endsWith(".json")) return "{}";
  if (fileName.endsWith(".html")) return "<>";
  return "•";
}

function getFileIconStyle(fileName) {
  if (fileName.endsWith(".jsx") || fileName.endsWith(".js")) {
    return {
      color: "#facc15",
      fontSize: "9px",
      fontWeight: "bold",
      width: "20px",
    };
  }
  if (fileName.endsWith(".html")) {
    return {
      color: "#f97316",
      fontSize: "9px",
      fontWeight: "bold",
      width: "20px",
    };
  }
  if (fileName.endsWith(".css")) {
    return {
      color: "#38bdf8",
      fontSize: "11px",
      fontWeight: "bold",
      width: "20px",
    };
  }
  if (fileName.endsWith(".json")) {
    return {
      color: "#a855f7",
      fontSize: "9px",
      fontWeight: "bold",
      width: "20px",
    };
  }
  return {
    color: "#94a3b8",
    fontSize: "9px",
    fontWeight: "bold",
    width: "20px",
  };
}

const styles = {
  container: {
    width: "100%",
    height: "100%",
    background: "#0f172a",
    color: "#e5e7eb",
    borderRight: "1px solid #1e293b",
    display: "flex",
    flexDirection: "column",
  },

  header: {
    height: "38px",
    padding: "0 14px",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    borderBottom: "1px solid #1e293b",
    background: "#090d16",
  },

  headerTitle: {
    fontSize: "11px",
    fontWeight: "700",
    letterSpacing: "0.08em",
    color: "#94a3b8",
  },

  fileCountBadge: {
    background: "rgba(148, 163, 184, 0.1)",
    color: "#94a3b8",
    fontSize: "10px",
    padding: "1px 6px",
    borderRadius: "10px",
  },

  projectSection: {
    padding: "10px 14px 6px",
    fontSize: "12px",
    fontWeight: "600",
    color: "#94a3b8",
    display: "flex",
    alignItems: "center",
    gap: "6px",
  },

  arrow: {
    fontSize: "10px",
  },

  projectTitle: {
    textTransform: "uppercase",
    letterSpacing: "0.05em",
    fontSize: "11px",
  },

  fileList: {
    flex: 1,
    overflowY: "auto",
    padding: "4px 6px",
    display: "flex",
    flexDirection: "column",
    gap: "2px",
  },

  emptyState: {
    padding: "20px 14px",
    color: "#64748b",
    fontSize: "12px",
    lineHeight: "1.5",
    display: "flex",
    flexDirection: "column",
    gap: "6px",
  },

  emptySubtext: {
    fontSize: "11px",
    color: "#475569",
  },

  fileButton: {
    width: "100%",
    display: "flex",
    alignItems: "center",
    gap: "8px",
    border: "none",
    padding: "6px 10px",
    borderRadius: "4px",
    cursor: "pointer",
    textAlign: "left",
    transition: "background 0.15s",
  },

  fileName: {
    fontSize: "12px",
    whiteSpace: "nowrap",
    overflow: "hidden",
    textOverflow: "ellipsis",
  },
};

export default FileExplorer;