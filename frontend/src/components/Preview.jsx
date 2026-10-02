import { useState } from "react";

function Preview({ srcDoc = "", projectId = null }) {
  const [refreshKey, setRefreshKey] = useState(0);
  const [device, setDevice] = useState("desktop"); // "desktop" or "mobile"

  const defaultHtml = `<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet" />
  <style>
    body {
      margin: 0;
      font-family: 'Inter', sans-serif;
      background: #0f172a;
      color: #f8fafc;
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 100vh;
      text-align: center;
      padding: 20px;
      box-sizing: border-box;
    }
    .card {
      max-width: 400px;
      background: #1e293b;
      padding: 32px;
      border-radius: 12px;
      border: 1px solid #334155;
    }
    h2 {
      font-size: 22px;
      margin-bottom: 8px;
      color: #38bdf8;
    }
    p {
      color: #94a3b8;
      font-size: 14px;
      line-height: 1.5;
    }
  </style>
</head>
<body>
  <div class="card">
    <h2>Interactive Live Preview</h2>
    <p>Describe your website in the chat prompt below. The autonomous multi-agent pipeline will generate the code and display the live result right here.</p>
  </div>
</body>
</html>`;

  const handleOpenNewTab = () => {
    const htmlToOpen = srcDoc || defaultHtml;
    const blob = new Blob([htmlToOpen], { type: "text/html" });
    const blobUrl = URL.createObjectURL(blob);
    window.open(blobUrl, "_blank");
  };

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <div style={styles.leftControls}>
          <div style={styles.dots}>
            <span style={{ ...styles.dot, background: "#ef4444" }} />
            <span style={{ ...styles.dot, background: "#f59e0b" }} />
            <span style={{ ...styles.dot, background: "#22c55e" }} />
          </div>
          <span style={styles.title}>Preview</span>
        </div>

        <div style={styles.deviceControls}>
          <button
            onClick={() => setDevice("desktop")}
            style={{
              ...styles.deviceBtn,
              background: device === "desktop" ? "#334155" : "transparent",
              color: device === "desktop" ? "#fff" : "#94a3b8",
            }}
          >
            Desktop
          </button>
          <button
            onClick={() => setDevice("mobile")}
            style={{
              ...styles.deviceBtn,
              background: device === "mobile" ? "#334155" : "transparent",
              color: device === "mobile" ? "#fff" : "#94a3b8",
            }}
          >
            Mobile
          </button>
        </div>

        <div style={styles.rightControls}>
          <button
            onClick={() => setRefreshKey((prev) => prev + 1)}
            style={styles.actionBtn}
            title="Reload Preview"
          >
            ↻ Reload
          </button>
          <button
            onClick={handleOpenNewTab}
            style={styles.actionBtn}
            title="Open in new window"
          >
            ↗ New Tab
          </button>
        </div>
      </div>

      <div style={styles.previewCanvas}>
        <div
          style={{
            ...styles.frameWrapper,
            maxWidth: device === "mobile" ? "375px" : "100%",
            boxShadow: device === "mobile" ? "0 20px 25px -5px rgba(0, 0, 0, 0.5)" : "none",
          }}
        >
          <iframe
            key={refreshKey}
            title="Website Preview"
            srcDoc={srcDoc || defaultHtml}
            style={styles.iframe}
            sandbox="allow-scripts allow-same-origin"
          />
        </div>
      </div>
    </div>
  );
}

const styles = {
  container: {
    display: "flex",
    flexDirection: "column",
    height: "100%",
    background: "#090d16",
  },

  header: {
    height: "38px",
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "0 14px",
    background: "#0f172a",
    borderBottom: "1px solid #1e293b",
  },

  leftControls: {
    display: "flex",
    alignItems: "center",
    gap: "10px",
  },

  dots: {
    display: "flex",
    gap: "5px",
  },

  dot: {
    width: "8px",
    height: "8px",
    borderRadius: "50%",
  },

  title: {
    fontSize: "12px",
    fontWeight: "600",
    color: "#cbd5e1",
  },

  deviceControls: {
    display: "flex",
    gap: "4px",
    background: "#090d16",
    padding: "2px",
    borderRadius: "4px",
    border: "1px solid #1e293b",
  },

  deviceBtn: {
    border: "none",
    padding: "3px 8px",
    borderRadius: "3px",
    fontSize: "11px",
    cursor: "pointer",
    fontWeight: "500",
  },

  rightControls: {
    display: "flex",
    gap: "6px",
  },

  actionBtn: {
    border: "1px solid #334155",
    background: "#1e293b",
    color: "#cbd5e1",
    padding: "3px 8px",
    borderRadius: "4px",
    cursor: "pointer",
    fontSize: "11px",
    fontWeight: "500",
  },

  previewCanvas: {
    flex: 1,
    display: "flex",
    justifyContent: "center",
    alignItems: "center",
    padding: "8px",
    background: "#020617",
    overflow: "hidden",
  },

  frameWrapper: {
    width: "100%",
    height: "100%",
    borderRadius: "6px",
    overflow: "hidden",
    transition: "max-width 0.3s ease",
  },

  iframe: {
    width: "100%",
    height: "100%",
    border: "none",
    background: "#fff",
  },
};

export default Preview;