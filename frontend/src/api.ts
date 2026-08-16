import type {
  Artifact,
  Algorithm,
  Dataset,
  Experiment,
  Project,
  TaskLog,
  User,
  Workspace,
} from './types';

const API_URL = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, '') || '/api/v1';

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set('Accept', 'application/json');
  if (init.body && !(init.body instanceof FormData)) headers.set('Content-Type', 'application/json');

  const response = await fetch(`${API_URL}${path}`, { ...init, headers, credentials: 'include' });
  if (response.status === 401 && typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent('nexus:session-expired'));
  }
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const payload = (await response.json()) as { detail?: string | { message?: string } };
      if (typeof payload.detail === 'string') message = payload.detail;
      if (payload.detail && typeof payload.detail === 'object' && payload.detail.message) {
        message = payload.detail.message;
      }
    } catch {
      // Preserve the HTTP status when the server does not return JSON.
    }
    throw new ApiError(response.status, message);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const api = {
  async login(username: string, password: string): Promise<void> {
    const body = new URLSearchParams({ username, password });
    const response = await fetch(`${API_URL}/auth/session`, {
      method: 'POST',
      headers: { Accept: 'application/json', 'Content-Type': 'application/x-www-form-urlencoded' },
      body,
      credentials: 'include',
    });
    if (!response.ok) throw new ApiError(response.status, 'Invalid username or password');
  },

  async refreshSession(): Promise<void> {
    await request<User>('/auth/session/refresh', { method: 'POST' });
  },

  async register(username: string, password: string): Promise<User> {
    return request<User>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
  },

  me(): Promise<User> {
    return request<User>('/auth/me');
  },

  getModels(): Promise<Algorithm[]> {
    return request<Algorithm[]>('/models');
  },

  logout(): Promise<void> {
    return request<void>('/auth/logout', { method: 'POST' });
  },

  getWorkspaces(): Promise<Workspace[]> {
    return request<Workspace[]>('/workspaces');
  },

  getProjects(workspaceId: number): Promise<Project[]> {
    return request<Project[]>(`/projects/workspace/${workspaceId}`);
  },

  getDatasets(projectId: number): Promise<Dataset[]> {
    return request<Dataset[]>(`/datasets/project/${projectId}`);
  },

  uploadDataset(projectId: number, name: string, targetColumn: string, file: File): Promise<Dataset> {
    const body = new FormData();
    body.append('project_id', String(projectId));
    body.append('dataset_name', name);
    if (targetColumn.trim()) body.append('target_column', targetColumn.trim());
    body.append('file', file);
    return request<Dataset>('/datasets', { method: 'POST', body });
  },

  getExperiments(projectId?: number): Promise<Experiment[]> {
    return request<Experiment[]>(projectId ? `/experiments?project_id=${projectId}` : '/experiments');
  },

  getExperiment(experimentId: number): Promise<Experiment> {
    return request<Experiment>(`/experiments/${experimentId}`);
  },

  runExperiment(payload: {
    name: string;
    project_id: number;
    dataset_version_id: number;
    target_column: string;
    algorithms: string[];
  }): Promise<Experiment> {
    return request<Experiment>('/experiments/run', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  cancelExperiment(experimentId: number): Promise<Experiment> {
    return request<Experiment>(`/experiments/${experimentId}/cancel`, { method: 'POST' });
  },

  getTimeline(experimentId: number): Promise<TaskLog[]> {
    return request<TaskLog[]>(`/timeline/${experimentId}`);
  },

  getArtifacts(experimentId: number): Promise<Artifact[]> {
    return request<Artifact[]>(`/artifacts/experiment/${experimentId}`);
  },

  async downloadArtifact(artifact: Artifact): Promise<void> {
    const response = await fetch(`${API_URL}/artifacts/${artifact.id}/download`, {
      credentials: 'include',
      headers: { Accept: artifact.content_type },
    });
    if (!response.ok) throw new ApiError(response.status, 'Artifact download failed');
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = artifact.filename;
    anchor.click();
    URL.revokeObjectURL(url);
  },
};
