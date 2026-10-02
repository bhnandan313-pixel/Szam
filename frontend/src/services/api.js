const API_BASE_URL =
  import.meta.env.VITE_API_URL || "http://localhost:5000/api";

async function request(endpoint, options = {}) {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    headers: {
      "Content-Type": "application/json",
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

    throw new Error(errorMessage);
  }

  return response.json();
}

export async function createProject(name = "Untitled Project") {
  return request("/projects", {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}

export async function getProject(projectId) {
  return request(`/projects/${projectId}`);
}

export async function runAgent(projectId, prompt) {
  return request("/agent/run", {
    method: "POST",
    body: JSON.stringify({
      project_id: projectId,
      prompt,
    }),
  });
}

export async function getProjectFiles(projectId) {
  return request(`/projects/${projectId}/files`);
}

export async function getFileContent(projectId, filePath) {
  return request(
    `/projects/${projectId}/files/content?path=${encodeURIComponent(filePath)}`
  );
}

export async function saveFile(projectId, filePath, content) {
  return request(`/projects/${projectId}/files`, {
    method: "PUT",
    body: JSON.stringify({
      path: filePath,
      content,
    }),
  });
}

export async function getAgentStatus(projectId) {
  return request(`/agent/status/${projectId}`);
}

export async function getPreview(projectId) {
  return request(`/preview/${projectId}`);
}

export function getRawPreviewUrl(projectId) {
  return `${API_BASE_URL}/preview/${projectId}/raw`;
}