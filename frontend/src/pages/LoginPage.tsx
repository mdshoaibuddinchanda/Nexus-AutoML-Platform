import { useState } from 'react';
import { ArrowRight, Layers3, LockKeyhole, ShieldCheck } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { ApiError } from '../api';
import { useAuth } from '../app/useAuth';

export function LoginPage() {
  const navigate = useNavigate();
  const { signIn, signUp } = useAuth();
  const [registering, setRegistering] = useState(false);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (password.length < 12) {
      toast.error('Use a password with at least 12 characters.');
      return;
    }
    setBusy(true);
    try {
      if (registering) await signUp(username, password);
      else await signIn(username, password);
      navigate('/app', { replace: true });
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : 'Unable to authenticate');
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-visual">
        <div className="brand-mark"><Layers3 size={18} /> Nexus</div>
        <div className="auth-visual-copy">
          <p className="eyebrow">Project workspace</p>
          <h1>Keep your project work in one place.</h1>
          <p>Upload datasets, compare experiments, and keep the results your team needs close at hand.</p>
        </div>
        <div className="security-note"><ShieldCheck size={18} /><span>Private project access · secure sessions</span></div>
      </section>
      <section className="auth-card-wrap">
        <div className="auth-card">
          <div className="mobile-brand brand-mark"><Layers3 size={18} /> Nexus</div>
          <div className="auth-card-header">
            <div className="icon-tile"><LockKeyhole size={20} /></div>
            <p className="eyebrow">Private workspace</p>
            <h2>{registering ? 'Create your account' : 'Sign in to Nexus'}</h2>
            <p>{registering ? 'Create a workspace for your projects and datasets.' : 'Use your workspace credentials to continue.'}</p>
          </div>
          <form onSubmit={submit} className="stack-form">
            <label>
              Username
              <input value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" required minLength={3} />
            </label>
            <label>
              Password
              <input value={password} onChange={(event) => setPassword(event.target.value)} type="password" autoComplete={registering ? 'new-password' : 'current-password'} required minLength={12} />
            </label>
            <button className="primary-button" type="submit" disabled={busy}>
              {busy ? 'Securing session…' : registering ? 'Create account' : 'Sign in'} <ArrowRight size={17} />
            </button>
          </form>
          <p className="auth-legal">Sessions expire automatically for your privacy. Never share your password.</p>
          <button className="text-button auth-switch" onClick={() => setRegistering((value) => !value)} type="button">
            {registering ? 'Already have an account? Sign in' : 'New to Nexus? Create an account'}
          </button>
        </div>
      </section>
    </main>
  );
}
