import { useContext } from 'react';
import { ProjectContext } from './project-context';

export function useProjectContext() {
  const context = useContext(ProjectContext);
  if (!context) throw new Error('useProjectContext must be used inside ProjectProvider');
  return context;
}
