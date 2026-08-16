import { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Beaker,
  ChevronDown,
  Database,
  Layers3,
  LogOut,
  Menu,
  Moon,
  PanelsTopLeft,
  Settings2,
  ShieldCheck,
  Sun,
  X,
} from 'lucide-react';
import { useAuth } from '../app/useAuth';
import { useProjectContext } from '../app/useProjectContext';
import { useTheme } from '../app/useTheme';

const navigation = [
  { to: '/app', label: 'Overview', icon: PanelsTopLeft, end: true },
  { to: '/app/datasets', label: 'Datasets', icon: Database },
  { to: '/app/experiments', label: 'Experiments', icon: Beaker },
];

export function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user, signOut, sessionWarning, extendSession } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const { workspaces, projects, workspaceId, projectId, setWorkspaceId, setProjectId, loading } = useProjectContext();
  const navigate = useNavigate();

  function logout() {
    signOut();
    navigate('/login', { replace: true });
  }

  return (
    <div className="app-frame">
      <aside className={`sidebar ${mobileOpen ? 'sidebar-open' : ''}`}>
        <div className="sidebar-brand"><div className="brand-symbol"><Layers3 size={17} /></div><span>Nexus</span><button className="icon-button mobile-only" onClick={() => setMobileOpen(false)} aria-label="Close navigation"><X size={19} /></button></div>
        <div className="workspace-picker">
          <span className="label-caps">Workspace</span>
          <div className="select-wrap"><select value={workspaceId ?? ''} onChange={(event) => setWorkspaceId(Number(event.target.value))} disabled={loading}><option value="">Choose workspace</option>{workspaces.map((workspace) => <option value={workspace.id} key={workspace.id}>{workspace.name}</option>)}</select><ChevronDown size={15} /></div>
          <span className="label-caps">Project</span>
          <div className="select-wrap"><select value={projectId ?? ''} onChange={(event) => setProjectId(Number(event.target.value))} disabled={loading || projects.length === 0}><option value="">Choose project</option>{projects.map((project) => <option value={project.id} key={project.id}>{project.name}</option>)}</select><ChevronDown size={15} /></div>
        </div>
        <nav className="sidebar-nav" aria-label="Main navigation">
          <span className="label-caps nav-caption">Workspace</span>
          {navigation.map(({ to, label, icon: Icon, end }) => <NavLink key={to} to={to} end={end} onClick={() => setMobileOpen(false)} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}><Icon size={18} /><span>{label}</span></NavLink>)}
        </nav>
        <div className="sidebar-bottom"><div className="security-card"><ShieldCheck size={18} /><div><strong>Private workspace</strong><span>Only you can access these projects.</span></div></div><button className="nav-link" onClick={() => navigate('/app/settings')}><Settings2 size={18} /><span>Settings</span></button></div>
      </aside>
      {mobileOpen && <button className="sidebar-overlay mobile-only" onClick={() => setMobileOpen(false)} aria-label="Close navigation" />}
      <main className="main-content">
        <header className="topbar"><button className="icon-button mobile-only" onClick={() => setMobileOpen(true)} aria-label="Open navigation"><Menu size={21} /></button><div className="topbar-spacer" /><div className="topbar-status"><span className="status-dot" /> System ready</div><button className="icon-button" onClick={toggleTheme} aria-label={`Use ${theme === 'light' ? 'dark' : 'light'} mode`} title={`Use ${theme === 'light' ? 'dark' : 'light'} mode`}>{theme === 'light' ? <Moon size={17} /> : <Sun size={17} />}</button><div className="user-menu"><div className="avatar">{user?.username.slice(0, 2).toUpperCase()}</div><span className="desktop-only">{user?.username}</span><button className="icon-button" onClick={logout} aria-label="Sign out"><LogOut size={17} /></button></div></header>
        <div className="page-container">{sessionWarning && <div className="session-banner" role="status"><p>Your session will expire soon. Continue to keep working.</p><div className="session-banner-actions"><button className="secondary-button" onClick={logout}>Sign out</button><button className="primary-button" onClick={() => void extendSession()}>Stay signed in</button></div></div>}<Outlet /></div>
      </main>
    </div>
  );
}
