import { CheckCircle2, Clock3, EyeOff, KeyRound, Lock, LogOut, Moon, ShieldCheck, Sun, type LucideIcon } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../app/useAuth';
import { useTheme } from '../app/useTheme';

function ControlRow({ icon: Icon, label, detail }: { icon: LucideIcon; label: string; detail: string }) {
  return <li><Icon size={15} /><span><strong>{label}</strong>{detail}</span></li>;
}

export function SettingsPage() {
  const { user, signOut } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  function logout() {
    signOut();
    navigate('/login', { replace: true });
  }

  return <div className="page-stack">
    <section className="page-heading"><div><p className="eyebrow">Account</p><h1>Settings</h1><p>Review your account, privacy defaults, and browser session.</p></div></section>
    <section className="settings-grid">
      <div className="surface-card settings-card"><div className="setting-icon"><ShieldCheck size={20} /></div><div><p className="eyebrow">Profile</p><h2>{user?.username}</h2><p>Your account owns its workspaces and projects. Access is checked on every request.</p></div><div className="setting-row"><span>Account status</span><strong className="status-text"><span className="status-dot" /> Active</strong></div><div className="setting-row"><span>Role</span><strong>{user?.is_admin ? 'Administrator' : 'Workspace owner'}</strong></div><div className="setting-row"><span>Member since</span><strong>{user?.created_at ? new Date(user.created_at).toLocaleDateString() : '—'}</strong></div></div>
      <div className="surface-card settings-card"><div className="setting-icon blue"><EyeOff size={20} /></div><div><p className="eyebrow">Privacy defaults</p><h2>Private by default</h2><p>These protections are enforced by the API rather than being optional display settings.</p></div><ul className="privacy-list"><ControlRow icon={CheckCircle2} label="Project access" detail="Only the workspace owner can view its data." /><ControlRow icon={CheckCircle2} label="File access" detail="Artifacts require an authenticated session." /><ControlRow icon={CheckCircle2} label="Server details" detail="Paths, secrets, and database fields stay private." /></ul></div>
      <div className="surface-card settings-card"><div className="setting-icon blue"><KeyRound size={20} /></div><div><p className="eyebrow">Session security</p><h2>Browser session</h2><p>Sessions use an HttpOnly cookie and expire automatically.</p></div><ul className="privacy-list"><ControlRow icon={Clock3} label="Automatic timeout" detail="30 minutes, with a warning before expiry." /><ControlRow icon={Lock} label="Credential storage" detail="The browser cannot read the session token." /></ul><button className="secondary-button" onClick={logout}><LogOut size={15} /> Sign out of this browser</button></div>
      <div className="surface-card settings-card"><div className="setting-icon"><Sun size={20} /></div><div><p className="eyebrow">Appearance</p><h2>{theme === 'light' ? 'Light mode' : 'Dark mode'}</h2><p>Choose a comfortable display theme. This preference stays in this browser only.</p></div><div className="setting-row"><span>Current theme</span><strong>{theme === 'light' ? 'Light' : 'Dark'}</strong></div><button className="secondary-button" onClick={toggleTheme}>{theme === 'light' ? <Moon size={15} /> : <Sun size={15} />} Use {theme === 'light' ? 'dark' : 'light'} mode</button></div>
    </section>
  </div>;
}
