import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { useAuth } from './app/useAuth';
import { ProjectProvider } from './app/ProjectContext';
import { AppShell as Layout } from './components/AppShell';
import { LoginPage } from './pages/LoginPage';

const OverviewPage = lazy(() => import('./pages/OverviewPage').then((module) => ({ default: module.OverviewPage })));
const DatasetsPage = lazy(() => import('./pages/DatasetsPage').then((module) => ({ default: module.DatasetsPage })));
const ExperimentsPage = lazy(() => import('./pages/ExperimentsPage').then((module) => ({ default: module.ExperimentsPage })));
const ExperimentDetailPage = lazy(() => import('./pages/ExperimentDetailPage').then((module) => ({ default: module.ExperimentDetailPage })));
const SettingsPage = lazy(() => import('./pages/SettingsPage').then((module) => ({ default: module.SettingsPage })));

function PageFallback() {
  return <div className="loading-page">Loading secure workspace…</div>;
}

function ProtectedRoutes() {
  const { user, loading } = useAuth();
  if (loading) return <PageFallback />;
  if (!user) return <Navigate to="/login" replace />;
  return <ProjectProvider><Layout /></ProjectProvider>;
}

export default function App() {
  return <Suspense fallback={<PageFallback />}><Routes>
    <Route path="/login" element={<LoginPage />} />
    <Route path="/app" element={<ProtectedRoutes />}>
      <Route index element={<OverviewPage />} />
      <Route path="datasets" element={<DatasetsPage />} />
      <Route path="experiments" element={<ExperimentsPage />} />
      <Route path="experiments/:experimentId" element={<ExperimentDetailPage />} />
      <Route path="settings" element={<SettingsPage />} />
    </Route>
    <Route path="*" element={<Navigate to="/app" replace />} />
  </Routes></Suspense>;
}
