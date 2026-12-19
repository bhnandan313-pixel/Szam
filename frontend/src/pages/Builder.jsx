import { useCallback, useEffect, useRef, useState } from "react";
import {
  ArrowLeft, Check, Code, Download, ExternalLink, Eye, Loader2,
  Monitor, PlugZap, RefreshCw, Rocket, Settings as SettingsIcon, Smartphone, Sparkles, Wallet,
} from "lucide-react";
import ChatPanel, { stepsFromEvents } from "../components/ChatPanel";
import CodePanel from "../components/CodePanel";
import PreviewPanel from "../components/PreviewPanel";
import ProjectIntegrations from "../components/ProjectIntegrations";
import {
  getProject, getAgentStatus, runAgent, getFileContent, saveFile,
  publishProject, buildProject, getPreviewPageUrl, getExportUrl,
} from "../services/api";
import { goHome } from "../App";

export default function Builder({ projectId }) {
  const [project, setProject] = useState(null);
  const [messages, setMessages] = useState([]);
  const [files, setFiles] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [code, setCode] = useState("");
  const [dirty, setDirty] = useState(false);
  const [saving, setSaving] = useState(false);
  const [building, setBuilding] = useState(false);
  const [loadingGen, setLoadingGen] = useState(false);
  const [liveSteps, setLiveSteps] = useState([]);
  const [view, setView] = useState("preview"); // preview | code
  const [device, setDevice] = useState("desktop");
  const [previewBust, setPreviewBust] = useState(0);
  const [published, setPublished] = useState(false);
  const [error, setError] = useState(null);
  const [toast, setToast] = useState(null);
  const [integrationsOpen, setIntegrationsOpen] = useState(false);

  const pollRef = useRef(null);
  const codeRef = useRef({ pid: projectId, file: null, content: "" });

  const showToast = (text) => {
    setToast(text);
    window.setTimeout(() => setToast(null), 3200);
  };

  const loadFile = useCallback(async (pid, path) => {
    if (!path) return;
    setSelectedFile(path);
    try {
      const { content } = await getFileContent(pid, path);
      setCode(content);
      setDirty(false);
      codeRef.current = { pid, file: path, content };
    } catch {
      setCode("// Could not load file.");
    }
  }, []);

  const refreshProject = useCallback(async (pid, { selectApp = false } = {}) => {
    const data = await getProject(pid);
    const proj = data.project;
    setProject(proj);
    setPublished(!!proj.published);
    setMessages(proj.messages || []);
    const fileList = proj.files || [];
    setFiles(fileList);
    if (selectApp) {
      const target = fileList.find((f) => f === "src/App.jsx") || fileList.find((f) => f === "src/index.css") || fileList[0];
      if (target) await loadFile(pid, target);
      setPreviewBust(Date.now());
    }
    return proj;
  }, [loadFile]);

  const stopPolling = () => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  };

  const startPolling = useCallback((pid) => {
    stopPolling();
    setLoadingGen(true);
    pollRef.current = setInterval(async () => {
      try {
        const status = await getAgentStatus(pid);
        setLiveSteps(stepsFromEvents(status.events || []));
        if (status.status === "completed" || status.status === "failed" || status.status === "error") {
          stopPolling();
          setLoadingGen(false);
          setLiveSteps([]);
          await refreshProject(pid, { selectApp: true });
          if (status.status === "completed") {
            showToast("App generated — preview is live");
            setView("preview");
          } else {
            setError(status.error || "Generation finished with issues. Check the chat for details.");
          }
        }
      } catch (e) {
        console.warn("status poll failed", e);
      }
    }, 900);
  }, [refreshProject]);

  // Initial load (+ resume polling if a generation is still running)
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await refreshProject(projectId, { selectApp: true });
        if (cancelled) return;
        const status = await getAgentStatus(projectId).catch(() => null);
        if (status?.status === "running") startPolling(projectId);
      } catch (e) {
        if (!cancelled) setError(e.message);
      }
    })();
    return () => { cancelled = true; stopPolling(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId]);

  const handleSend = async (prompt) => {
    setError(null);
    setMessages((prev) => [...prev, { id: `local-${Date.now()}`, role: "user", text: prompt }]);
    setLiveSteps(stepsFromEvents([]));
    try {
      await runAgent(projectId, prompt);
      startPolling(projectId);
    } catch (e) {
      setError(e.message);
      setLoadingGen(false);
    }
  };

  const handleSave = async () => {
    const file = codeRef.current.file || selectedFile;
    if (!file || !dirty) return;
    setSaving(true);
    try {
      await saveFile(projectId, file, code);
      codeRef.current.content = code;
      setDirty(false);
      showToast("Saved — click Rebuild to update the preview");
      if (file === "preview.html") setPreviewBust(Date.now());
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  const handleBuild = async () => {
    if (dirty) await handleSave();
    setBuilding(true);
    setError(null);
    try {
      const res = await buildProject(projectId);
      setPreviewBust(Date.now());
      showToast(res.result?.message || "Preview rebuilt");
    } catch (e) {
      setError(e.message);
    } finally {
      setBuilding(false);
    }
  };

  const handlePublish = async () => {
    try {
      await publishProject(projectId);
      setPublished(true);
      setPreviewBust(Date.now());
      showToast("Published! Anyone with the preview link can view your app.");
    } catch (e) {
      setError(e.message);
    }
  };

  const previewUrl = `${getPreviewPageUrl(projectId)}?v=${previewBust}`;
  const hasPreview = files.length > 0;

  return (
    <div className="builder">
      <header className="builder-top">
        <div className="left">
          <button className="icon-btn" onClick={goHome} title="Back to projects"><ArrowLeft size={18} /></button>
          <span className="brand" style={{ fontSize: 16 }}>
            <span className="brand-mark" style={{ width: 26, height: 26 }}><Sparkles size={14} /></span>
          </span>
          <span className="project-name" title={project?.name || ""}>{project?.name || "Loading…"}</span>
          {project?.preview_mode === "build" && <span className="pill">Built app</span>}
        </div>

        <div className="seg" role="tablist" aria-label="View">
          <button className={view === "preview" ? "active" : ""} onClick={() => setView("preview")}><Eye size={15} /> Preview</button>
          <button className={view === "code" ? "active" : ""} onClick={() => setView("code")}><Code size={15} /> Code</button>
        </div>

        <div className="right">
          <button className={`icon-btn ${device === "desktop" ? "active" : ""}`} onClick={() => setDevice("desktop")} title="Desktop view"><Monitor size={17} /></button>
          <button className={`icon-btn ${device === "mobile" ? "active" : ""}`} onClick={() => setDevice("mobile")} title="Mobile view"><Smartphone size={17} /></button>
          <button className="icon-btn" onClick={() => setPreviewBust(Date.now())} title="Refresh preview"><RefreshCw size={16} /></button>
          <a className="icon-btn" href={getPreviewPageUrl(projectId)} target="_blank" rel="noreferrer" title="Open preview in new tab" style={{ textDecoration: "none" }}>
            <ExternalLink size={16} />
          </a>
          <button className="btn-ghost" onClick={() => setIntegrationsOpen(true)} title="Connect Supabase / push GitHub"><PlugZap size={15} /> <span className="hide-sm">Connect</span></button>
          <a className="btn-ghost" href={getExportUrl(projectId)} download title="Download project ZIP" style={{ textDecoration: "none" }}>
            <Download size={15} /> <span className="hide-sm">Export</span>
          </a>
          <a className="icon-btn" href="#/settings" title="Settings & API keys"><SettingsIcon size={16} /></a>
          <a className="icon-btn" href="#/billing" title="Credits & billing"><Wallet size={16} /></a>
          <button className="btn-black" onClick={handlePublish} disabled={published && false}>
            {published ? <><Check size={15} /> Published</> : <><Rocket size={15} /> Publish</>}
          </button>
        </div>
      </header>

      {error && <div className="alert-bar">{error}</div>}

      <div className="builder-main">
        <ChatPanel
          messages={messages}
          loading={loadingGen}
          liveSteps={liveSteps}
          onSend={handleSend}
        />

        {view === "preview" ? (
          <PreviewPanel
            previewUrl={previewUrl}
            hasPreview={hasPreview}
            device={device}
            displayUrl={`szam.app/preview/${projectId}`}
          />
        ) : (
          <CodePanel
            files={files}
            selectedFile={selectedFile}
            code={code}
            dirty={dirty}
            saving={saving}
            building={building}
            onSelect={(f) => loadFile(projectId, f)}
            onChange={(v) => { setCode(v); setDirty(v !== codeRef.current.content); }}
            onSave={handleSave}
            onBuild={handleBuild}
          />
        )}
      </div>

      {loadingGen && (
        <div className="toast"><Loader2 size={15} className="spin" /> Szam is building your app…</div>
      )}
      {toast && !loadingGen && (
        <div className="toast"><Check size={15} /> {toast}</div>
      )}

      <ProjectIntegrations
        projectId={projectId}
        open={integrationsOpen}
        onClose={() => setIntegrationsOpen(false)}
        onToast={showToast}
      />
    </div>
  );
}
