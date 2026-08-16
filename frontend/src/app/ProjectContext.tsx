import { useEffect, useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { api } from '../api';
import { ProjectContext } from './project-context';

export function ProjectProvider({ children }: { children: React.ReactNode }) {
  const [workspaceId, setWorkspaceId] = useState<number>();
  const [projectId, setProjectId] = useState<number>();
  const workspacesQuery = useQuery({ queryKey: ['workspaces'], queryFn: api.getWorkspaces });
  const projectsQuery = useQuery({
    queryKey: ['projects', workspaceId],
    queryFn: () => api.getProjects(workspaceId as number),
    enabled: workspaceId !== undefined,
  });

  useEffect(() => {
    if (workspaceId === undefined && workspacesQuery.data?.[0]) setWorkspaceId(workspacesQuery.data[0].id);
  }, [workspacesQuery.data, workspaceId]);

  useEffect(() => {
    if (projectId === undefined && projectsQuery.data?.[0]) setProjectId(projectsQuery.data[0].id);
    if (projectId !== undefined && projectsQuery.data && !projectsQuery.data.some((item) => item.id === projectId)) {
      setProjectId(projectsQuery.data[0]?.id);
    }
  }, [projectId, projectsQuery.data]);

  const value = useMemo(
    () => ({
      workspaces: workspacesQuery.data ?? [],
      projects: projectsQuery.data ?? [],
      workspaceId,
      projectId,
      setWorkspaceId: (id: number) => {
        setWorkspaceId(id);
        setProjectId(undefined);
      },
      setProjectId,
      loading: workspacesQuery.isLoading || projectsQuery.isLoading,
    }),
    [projectsQuery.data, projectsQuery.isLoading, workspaceId, workspacesQuery.data, workspacesQuery.isLoading, projectId],
  );

  return <ProjectContext.Provider value={value}>{children}</ProjectContext.Provider>;
}
