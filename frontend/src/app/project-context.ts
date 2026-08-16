import { createContext } from 'react';
import type { Project, Workspace } from '../types';

export interface ProjectContextValue {
  workspaces: Workspace[];
  projects: Project[];
  workspaceId: number | undefined;
  projectId: number | undefined;
  setWorkspaceId: (id: number) => void;
  setProjectId: (id: number) => void;
  loading: boolean;
}

export const ProjectContext = createContext<ProjectContextValue | null>(null);
