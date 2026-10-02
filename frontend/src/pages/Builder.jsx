import { useState, useRef, useEffect } from "react";
import ChatBox from "../components/ChatBox";
import FileExplorer from "../components/FileExplorer";
import CodeEditor from "../components/CodeEditor";
import Preview from "../components/Preview";
import AgentStatus from "../components/AgentStatus";
import {
  createProject,
  runAgent,
  getAgentStatus,
  getProjectFiles,
  getFileContent,
  getPreview,
  saveFile,
} from "../services/api";

const STATUS_MESSAGES = {
  waiting:       "Waiting...",
  running:       "In progress...",
  completed:     "Done",
  needs_changes: "Revising...",
  error:         "Error occurred",
  failed:        "Failed",
};

const INITIAL_AGENTS = [
  { name: "Planner",  status: "waiting", message: "Ready" },
  { name: "Coder",    status: "waiting", message: "Ready" },
  { name: "Reviewer", status: "waiting", message: "Ready" },
  { name: "Tester",   status: "waiting", message: "Ready" },
];

function Builder() {
  const [loading, setLoading]           = useState(false);
  const [projectId, setProjectId]       = useState(null);
  const [files, setFiles]               = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [code, setCode]                 = useState("");
  const [preview, setPreview]           = useState("");
  const [agents, setAgents]             = useState(INITIAL_AGENTS);
  const [error, setError]               = useState(null);
  const [messages, setMessages]         = useState([
    {
      id: "welcome",
      role: "ai",
      text: "Welcome to AI Website Builder! Describe what you'd like to build and our multi-agent team will create it for you.",
    },
  ]);

  const projectIdRef = useRef(null);
  const pollTimerRef = useRef(null);

  // Clean up any ongoing polling timer when unmounting
  useEffect(() => {
    return () => {
      if (pollTimerRef.current) {
        clearInterval(pollTimerRef.current);
      }
    };
  }, []);

  const handleSend = async (prompt) => {
    setLoading(true);
    setError(null);

    // Append user prompt to chat history
    setMessages((prev) => [
      ...prev,
      { id: Date.now().toString(), role: "user", text: prompt },
    ]);

    // Reset agent status cards to waiting/in-progress
    setAgents([
      { name: "Planner",  status: "running", message: "Analyzing prompt..." },
      { name: "Coder",    status: "waiting", message: "Waiting for plan..." },
      { name: "Reviewer", status: "waiting", message: "Waiting for code..." },
      { name: "Tester",   status: "waiting", message: "Waiting for build..." },
    ]);

    try {
      // Create project once per session
      let pid = projectIdRef.current;
      if (!pid) {
        const proj = await createProject("AI Website");
        pid = proj.project_id;
        projectIdRef.current = pid;
        setProjectId(pid);
      }

      // Trigger asynchronous agent execution
      await runAgent(pid, prompt);

      // Start real-time status polling
      startPolling(pid);
    } catch (err) {
      setError(err.message);
      setLoading(false);
      setMessages((prev) => [
        ...prev,
        {
          id: (Date.now() + 1).toString(),
          role: "ai",
          text: `Error starting agents: ${err.message}`,
        },
      ]);
    }
  };

  const startPolling = (pid) => {
    if (pollTimerRef.current) {
      clearInterval(pollTimerRef.current);
    }

    pollTimerRef.current = setInterval(async () => {
      try {
        const statusData = await getAgentStatus(pid);

        // Update agent status cards live
        if (statusData.agents) {
          const ORDER = ["planner", "coder", "reviewer", "tester"];
          const updatedAgents = ORDER.map((key) => {
            const agentStatus = statusData.agents[key] || "waiting";
            const customMessage = statusData.agent_messages?.[key];
            return {
              name: key.charAt(0).toUpperCase() + key.slice(1),
              status: agentStatus,
              message: customMessage || STATUS_MESSAGES[agentStatus] || "Waiting...",
            };
          });
          setAgents(updatedAgents);
        }

        // Check if entire pipeline finished
        if (statusData.status === "completed") {
          clearInterval(pollTimerRef.current);
          pollTimerRef.current = null;
          await handleExecutionSuccess(pid, statusData.warning);
        } else if (statusData.status === "failed" || statusData.status === "error") {
          clearInterval(pollTimerRef.current);
          pollTimerRef.current = null;
          const errMsg = statusData.error || "Generation pipeline encountered an issue.";
          setError(errMsg);
          setLoading(false);
          setMessages((prev) => [
            ...prev,
            {
              id: (Date.now() + 1).toString(),
              role: "ai",
              text: `Pipeline finished with issues: ${errMsg}`,
            },
          ]);
        }
      } catch (err) {
        // Polling error — keep retrying or stop if excessive
        console.warn("Status poll error:", err);
      }
    }, 800);
  };

  const handleExecutionSuccess = async (pid, warning = null) => {
    try {
      // 1. Fetch file list
      const { files: fileList } = await getProjectFiles(pid);
      setFiles(fileList || []);

      // 2. Auto-load App.jsx or first file into editor
      const target =
        fileList.find((f) => f === "src/App.jsx") || fileList[0];

      if (target) {
        await handleFileSelect(pid, target);
      }

      // 3. Fetch preview HTML
      try {
        const previewData = await getPreview(pid);
        if (previewData.html) {
          setPreview(previewData.html);
        }
      } catch (e) {
        console.warn("Could not load preview:", e);
      }

      // 4. Append message in chat
      const aiResponseText = warning
        ? `Website generated based on your prompt!\n\n⚠ Note on LLM API: ${warning}\n(To enable full live AI code generation, top up your DeepSeek balance or switch to a free Groq / Gemini key in .env)`
        : `Website generated successfully! You can inspect and edit the generated code in the editor or view the live preview.`;

      setMessages((prev) => [
        ...prev,
        {
          id: (Date.now() + 1).toString(),
          role: "ai",
          text: aiResponseText,
        },
      ]);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleFileSelect = async (pid, filePath) => {
    const resolvedPid = pid ?? projectIdRef.current;
    if (!resolvedPid) return;

    setSelectedFile(filePath);
    try {
      const { content } = await getFileContent(resolvedPid, filePath);
      setCode(content);
    } catch {
      setCode("// Could not load file.");
    }
  };

  const handleCodeChange = async (newCode) => {
    setCode(newCode);
    const pid = projectIdRef.current;
    if (selectedFile && pid) {
      try {
        await saveFile(pid, selectedFile, newCode);
        // If user manually edited preview.html, reflect immediately in the preview panel
        if (selectedFile === "preview.html") {
          setPreview(newCode);
        }
      } catch (err) {
        console.error("Auto-save failed:", err);
      }
    }
  };

  return (
    <div style={styles.app}>
      {/* Left Column: File Explorer */}
      <aside style={styles.left}>
        <FileExplorer
          files={files}
          selectedFile={selectedFile}
          onSelect={(f) => handleFileSelect(null, f)}
        />
      </aside>

      {/* Center Column: Code Editor */}
      <main style={styles.center}>
        {error && <div style={styles.errorBanner}>⚠ {error}</div>}
        <CodeEditor
          fileName={selectedFile || (files.length > 0 ? "Select a file..." : "Waiting for generation...")}
          code={code}
          onChange={handleCodeChange}
        />
      </main>

      {/* Right Column: Preview + Agents Pipeline + Chat */}
      <section style={styles.right}>
        <div style={styles.preview}>
          <Preview srcDoc={preview} projectId={projectId} />
        </div>

        <div style={styles.agents}>
          <AgentStatus agents={agents} />
        </div>

        <div style={styles.chat}>
          <ChatBox onSend={handleSend} loading={loading} messages={messages} />
        </div>
      </section>
    </div>
  );
}

const styles = {
  app: {
    display: "flex",
    height: "100vh",
    background: "#020617",
    overflow: "hidden",
  },

  left: {
    width: "240px",
    flexShrink: 0,
    height: "100%",
  },

  center: {
    flex: 1,
    minWidth: 0,
    display: "flex",
    flexDirection: "column",
    height: "100%",
    borderRight: "1px solid #1e293b",
  },

  errorBanner: {
    background: "#450a0a",
    color: "#fca5a5",
    padding: "8px 16px",
    fontSize: "13px",
    borderBottom: "1px solid #7f1d1d",
  },

  right: {
    width: "540px",
    flexShrink: 0,
    display: "flex",
    flexDirection: "column",
    height: "100%",
  },

  preview: {
    flex: 1,
    minHeight: "260px",
  },

  agents: {
    padding: "8px",
    background: "#0b1120",
    borderTop: "1px solid #1e293b",
  },

  chat: {
    height: "300px",
    padding: "8px",
    background: "#0b1120",
    borderTop: "1px solid #1e293b",
  },
};

export default Builder;