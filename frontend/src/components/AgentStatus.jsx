function AgentStatus({ agents = [] }) {
  const idleAgents = [
    { name: "Planner",  status: "waiting", message: "Ready" },
    { name: "Coder",    status: "waiting", message: "Ready" },
    { name: "Reviewer", status: "waiting", message: "Ready" },
    { name: "Tester",   status: "waiting", message: "Ready" },
  ];

  const list = agents.length ? agents : idleAgents;

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <div style={styles.headerLeft}>
          <span style={styles.headerTitle}>AGENTS PIPELINE</span>
        </div>
        <span style={styles.count}>{list.filter(a => a.status === "completed").length}/{list.length}</span>
      </div>

      <div style={styles.list}>
        {list.map((agent) => {
          const styleInfo = getStatusInfo(agent.status);

          return (
            <div
              key={agent.name}
              style={{
                ...styles.agent,
                background: agent.status === "running" ? "#1e293b" : "transparent",
                borderLeft: agent.status === "running" ? "3px solid #3b82f6" : "3px solid transparent",
              }}
            >
              <div
                style={{
                  ...styles.icon,
                  background: styleInfo.bg,
                  color: styleInfo.color,
                  borderColor: styleInfo.border,
                }}
              >
                <span style={agent.status === "running" ? styles.spinner : {}}>
                  {styleInfo.icon}
                </span>
              </div>

              <div style={styles.info}>
                <div style={styles.agentNameRow}>
                  <span style={styles.agentName}>{agent.name} Agent</span>
                </div>
                <div style={styles.message}>{agent.message || "Waiting..."}</div>
              </div>

              <div
                style={{
                  ...styles.badge,
                  color: styleInfo.color,
                  background: styleInfo.bg,
                  borderColor: styleInfo.border,
                }}
              >
                {styleInfo.label}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function getStatusInfo(status) {
  switch (status) {
    case "completed":
      return {
        icon: "✓",
        label: "Done",
        color: "#4ade80",
        bg: "rgba(34, 197, 94, 0.12)",
        border: "rgba(34, 197, 94, 0.25)",
      };
    case "running":
      return {
        icon: "↻",
        label: "Running",
        color: "#60a5fa",
        bg: "rgba(59, 130, 246, 0.15)",
        border: "rgba(59, 130, 246, 0.3)",
      };
    case "needs_changes":
      return {
        icon: "⚠",
        label: "Revising",
        color: "#fb923c",
        bg: "rgba(251, 146, 60, 0.15)",
        border: "rgba(251, 146, 60, 0.3)",
      };
    case "failed":
    case "error":
      return {
        icon: "✕",
        label: "Failed",
        color: "#f87171",
        bg: "rgba(239, 68, 68, 0.15)",
        border: "rgba(239, 68, 68, 0.3)",
      };
    default:
      return {
        icon: "○",
        label: "Waiting",
        color: "#94a3b8",
        bg: "rgba(148, 163, 184, 0.08)",
        border: "rgba(148, 163, 184, 0.15)",
      };
  }
}

const styles = {
  container: {
    background: "#0f172a",
    color: "#fff",
    borderRadius: "8px",
    border: "1px solid #1e293b",
    overflow: "hidden",
  },

  header: {
    height: "38px",
    padding: "0 14px",
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    borderBottom: "1px solid #1e293b",
    background: "#090d16",
  },

  headerLeft: {
    display: "flex",
    alignItems: "center",
    gap: "6px",
  },

  headerTitle: {
    fontSize: "11px",
    fontWeight: "700",
    letterSpacing: "0.08em",
    color: "#94a3b8",
  },

  count: {
    color: "#38bdf8",
    fontSize: "11px",
    fontWeight: "600",
    background: "rgba(56, 189, 248, 0.1)",
    padding: "2px 8px",
    borderRadius: "10px",
  },

  list: {
    padding: "6px",
    display: "flex",
    flexDirection: "column",
    gap: "4px",
  },

  agent: {
    display: "flex",
    alignItems: "center",
    gap: "10px",
    padding: "8px 10px",
    borderRadius: "6px",
    transition: "background 0.2s ease",
  },

  icon: {
    width: "24px",
    height: "24px",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    borderRadius: "6px",
    fontSize: "12px",
    fontWeight: "bold",
    border: "1px solid transparent",
    flexShrink: 0,
  },

  spinner: {
    display: "inline-block",
  },

  info: {
    flex: 1,
    minWidth: 0,
  },

  agentNameRow: {
    display: "flex",
    alignItems: "center",
    gap: "6px",
  },

  agentName: {
    fontSize: "12px",
    fontWeight: "600",
    color: "#f1f5f9",
  },

  message: {
    marginTop: "2px",
    fontSize: "11px",
    color: "#94a3b8",
    whiteSpace: "nowrap",
    overflow: "hidden",
    textOverflow: "ellipsis",
  },

  badge: {
    fontSize: "10px",
    fontWeight: "600",
    padding: "2px 7px",
    borderRadius: "4px",
    border: "1px solid transparent",
    textTransform: "capitalize",
    flexShrink: 0,
  },
};

export default AgentStatus;