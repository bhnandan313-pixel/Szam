const API_BASE_URL =
  import.meta.env.VITE_API_URL || "http://localhost:5000/api";

const TOKEN_KEY = "szam_token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY) || "";
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function request(endpoint, options = {}) {
  const token = getToken();
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    let errorMessage = `Request failed with status ${response.status}`;
    try {
      const data = await response.json();
      errorMessage = data.message || data.error || errorMessage;
    } catch {
      // Response was not JSON.
    }
    const err = new Error(errorMessage);
    err.status = response.status;
    if (response.status === 401) setToken("");
    throw err;
  }

  return response.json();
}

const post = (path, body = {}) =>
  request(path, { method: "POST", body: JSON.stringify(body) });
const put = (path, body = {}) =>
  request(path, { method: "PUT", body: JSON.stringify(body) });

// ------------------------------------------------------------------ health
export const getHealth = () => request("/health");
export const getTemplates = () => request("/templates");

// ------------------------------------------------------------------ auth
export async function register(name, email, password) {
  const data = await post("/auth/register", { name, email, password });
  setToken(data.token);
  return data;
}

export async function login(email, password) {
  const data = await post("/auth/login", { email, password });
  setToken(data.token);
  return data;
}

export function logout() {
  setToken("");
  return post("/auth/logout").catch(() => ({ success: true }));
}

export const getMe = () => request("/auth/me");

// ------------------------------------------------------------------ settings: API keys
export const listKeys = () => request("/settings/keys");
export const addKey = (payload) => post("/settings/keys", payload);
export const deleteKey = (id) => request(`/settings/keys/${id}`, { method: "DELETE" });
export const setDefaultKey = (id) => put(`/settings/keys/${id}/default`);
export const testKey = (payload) => post("/settings/keys/test", payload);

// ------------------------------------------------------------------ integrations (global)
export const getIntegrationsStatus = () => request("/integrations");
export const connectCopilotToken = (token) => post("/integrations/copilot/token", { token });
export const disconnectCopilot = () => request("/integrations/copilot", { method: "DELETE" });
export const copilotDeviceStart = () => post("/integrations/copilot/device/start");
export const copilotDevicePoll = (pending_id) => post("/integrations/copilot/device/poll", { pending_id });
export const connectGithubToken = (token) => post("/integrations/github/token", { token });
export const disconnectGithub = () => request("/integrations/github", { method: "DELETE" });

// ------------------------------------------------------------------ billing
export const getPlans = () => request("/billing/plans");
export const getUsage = () => request("/billing/usage");
export const upgradePlan = (plan) => post("/billing/upgrade", { plan });

// ------------------------------------------------------------------ projects
export async function createProject(name = "Untitled Project", prompt = "") {
  return request("/projects", { method: "POST", body: JSON.stringify({ name, prompt }) });
}

export const listProjects = () => request("/projects");
export const getProject = (projectId) => request(`/projects/${projectId}`);

export async function renameProject(projectId, name) {
  return request(`/projects/${projectId}`, { method: "PATCH", body: JSON.stringify({ name }) });
}

export const deleteProject = (projectId) => request(`/projects/${projectId}`, { method: "DELETE" });
export const publishProject = (projectId) => post(`/projects/${projectId}/publish`);
export const buildProject = (projectId) => post(`/projects/${projectId}/build`);

export async function runAgent(projectId, prompt) {
  return post("/agent/run", { project_id: projectId || undefined, prompt });
}

export const getAgentStatus = (projectId) => request(`/agent/status/${projectId}`);
export const getProjectFiles = (projectId) => request(`/projects/${projectId}/files`);

export async function getFileContent(projectId, filePath) {
  return request(`/projects/${projectId}/files/content?path=${encodeURIComponent(filePath)}`);
}

export async function saveFile(projectId, filePath, content) {
  return put(`/projects/${projectId}/files`, { path: filePath, content });
}

export const getPreview = (projectId) => request(`/preview/${projectId}`);
export const getPreviewPageUrl = (projectId) => `${API_BASE_URL}/preview/${projectId}/page`;
export const getExportUrl = (projectId) => `${API_BASE_URL}/projects/${projectId}/export`;

// ------------------------------------------------------------------ project integrations
export const getProjectIntegrations = (projectId) => request(`/projects/${projectId}/integrations`);
export const saveSupabase = (projectId, url, anon_key) =>
  put(`/projects/${projectId}/integrations/supabase`, { url, anon_key });
export const testSupabase = (projectId, url, anon_key) =>
  post(`/projects/${projectId}/integrations/supabase/test`, { url, anon_key });
export const pushGithub = (projectId, repo_name, isPrivate = false) =>
  post(`/projects/${projectId}/integrations/github/push`, { repo_name, private: isPrivate });

export { API_BASE_URL };
