import { useState, useRef, useEffect } from "react";

function ChatBox({ onSend, loading = false, messages = [] }) {
  const [input, setInput] = useState("");
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const handleSubmit = (e) => {
    e?.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || loading) return;

    onSend?.(trimmed);
    setInput("");
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const defaultMessages = [
    {
      id: "init",
      role: "ai",
      text: "Hello! Describe the website you want to build (e.g., 'Modern Portfolio with Dark Mode and Project Showcase').",
    },
  ];

  const displayMessages = messages.length ? messages : defaultMessages;

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <div style={styles.titleInfo}>
          <span style={styles.title}>AI Website Architect</span>
          <span style={styles.subtitle}>Autonomous multi-agent builder</span>
        </div>
        <div style={styles.statusPill}>
          <span
            style={{
              ...styles.dot,
              background: loading ? "#38bdf8" : "#22c55e",
            }}
          />
          <span style={styles.statusText}>
            {loading ? "Agents Active" : "Online"}
          </span>
        </div>
      </div>

      <div style={styles.messagesContainer}>
        {displayMessages.map((msg, index) => {
          const isUser = msg.role === "user";
          return (
            <div
              key={msg.id || index}
              style={{
                ...styles.messageRow,
                justifyContent: isUser ? "flex-end" : "flex-start",
              }}
            >
              {!isUser && <div style={styles.aiAvatar}>AI</div>}

              <div
                style={{
                  ...styles.bubble,
                  background: isUser ? "#2563eb" : "#1e293b",
                  color: isUser ? "#ffffff" : "#f1f5f9",
                  borderBottomRightRadius: isUser ? "2px" : "12px",
                  borderBottomLeftRadius: isUser ? "12px" : "2px",
                }}
              >
                {msg.text}
              </div>
            </div>
          );
        })}

        {loading && (
          <div style={styles.messageRow}>
            <div style={styles.aiAvatar}>AI</div>
            <div style={styles.loadingBubble}>
              <span style={styles.typingDot}>●</span>
              <span style={styles.typingDot}>●</span>
              <span style={styles.typingDot}>●</span>
              <span style={styles.loadingText}>Agents are collaborating...</span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <form onSubmit={handleSubmit} style={styles.form}>
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask AI to build or refine your website..."
          rows={2}
          style={styles.textarea}
          disabled={loading}
        />

        <div style={styles.bottomBar}>
          <span style={styles.shortcutHint}>↵ to send, Shift+↵ for new line</span>
          <button
            type="submit"
            disabled={loading || !input.trim()}
            style={{
              ...styles.sendBtn,
              opacity: loading || !input.trim() ? 0.5 : 1,
              cursor: loading || !input.trim() ? "not-allowed" : "pointer",
            }}
          >
            {loading ? "Building..." : "Send Prompt"}
          </button>
        </div>
      </form>
    </div>
  );
}

const styles = {
  container: {
    display: "flex",
    flexDirection: "column",
    height: "100%",
    background: "#0f172a",
    color: "#fff",
    borderRadius: "8px",
    border: "1px solid #1e293b",
    overflow: "hidden",
  },

  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    padding: "10px 14px",
    background: "#090d16",
    borderBottom: "1px solid #1e293b",
  },

  titleInfo: {
    display: "flex",
    flexDirection: "column",
  },

  title: {
    fontSize: "13px",
    fontWeight: "700",
    color: "#f8fafc",
  },

  subtitle: {
    fontSize: "11px",
    color: "#64748b",
  },

  statusPill: {
    display: "flex",
    alignItems: "center",
    gap: "6px",
    background: "rgba(15, 23, 42, 0.6)",
    padding: "3px 8px",
    borderRadius: "12px",
    border: "1px solid #1e293b",
  },

  dot: {
    width: "7px",
    height: "7px",
    borderRadius: "50%",
  },

  statusText: {
    fontSize: "11px",
    color: "#94a3b8",
    fontWeight: "500",
  },

  messagesContainer: {
    flex: 1,
    padding: "12px",
    overflowY: "auto",
    display: "flex",
    flexDirection: "column",
    gap: "10px",
  },

  messageRow: {
    display: "flex",
    alignItems: "flex-end",
    gap: "8px",
  },

  aiAvatar: {
    width: "24px",
    height: "24px",
    borderRadius: "6px",
    background: "linear-gradient(135deg, #3b82f6, #6366f1)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    fontSize: "10px",
    fontWeight: "bold",
    color: "#fff",
    flexShrink: 0,
  },

  bubble: {
    maxWidth: "85%",
    padding: "8px 12px",
    borderRadius: "12px",
    fontSize: "13px",
    lineHeight: "1.45",
    wordBreak: "break-word",
  },

  loadingBubble: {
    background: "#1e293b",
    color: "#94a3b8",
    padding: "8px 12px",
    borderRadius: "12px",
    borderBottomLeftRadius: "2px",
    fontSize: "12px",
    display: "flex",
    alignItems: "center",
    gap: "6px",
  },

  typingDot: {
    color: "#38bdf8",
    fontSize: "10px",
  },

  loadingText: {
    marginLeft: "4px",
    color: "#94a3b8",
  },

  form: {
    padding: "8px 10px",
    borderTop: "1px solid #1e293b",
    background: "#090d16",
    display: "flex",
    flexDirection: "column",
    gap: "6px",
  },

  textarea: {
    width: "100%",
    boxSizing: "border-box",
    resize: "none",
    padding: "8px 10px",
    borderRadius: "6px",
    border: "1px solid #334155",
    background: "#0f172a",
    color: "#f8fafc",
    outline: "none",
    fontSize: "13px",
    fontFamily: "inherit",
    lineHeight: "1.4",
  },

  bottomBar: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
  },

  shortcutHint: {
    fontSize: "11px",
    color: "#64748b",
  },

  sendBtn: {
    border: "none",
    borderRadius: "5px",
    padding: "6px 14px",
    background: "#2563eb",
    color: "#fff",
    fontSize: "12px",
    fontWeight: "600",
    transition: "background 0.2s",
  },
};

export default ChatBox;