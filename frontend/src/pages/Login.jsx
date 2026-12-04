import { useState } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { Icon } from '../icons.jsx';
import { API_BASE, DEV_USER } from '../api/index.js';
import { useSession } from '../session.jsx';
import { FIREBASE_ENABLED, signInMessage } from '../auth/firebase.js';
import './login.css';

const POINTS = [
  'Upload 2 to 5 PDF estimates per project',
  'Check and correct every extracted field',
  'Compare price, materials, and services side by side',
];

const field = { padding: '10px 12px', border: '1px solid var(--slate-300)', borderRadius: 8, font: 'inherit' };

export default function Login() {
  const { session, signInDemo, signInDev, signInPasscode, signInAccount } = useSession();
  const [passcode, setPasscode] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [accountError, setAccountError] = useState('');
  const [error, setError] = useState('');
  const [checking, setChecking] = useState(false);
  const navigate = useNavigate();
  const [tab, setTab] = useState('signin');
  if (session) return <Navigate to="/dashboard" replace />;

  const demo = () => {
    signInDemo();
    navigate('/dashboard');
  };
  const dev = () => {
    signInDev();
    navigate('/dashboard');
  };

  const enter = async (event) => {
    event.preventDefault();
    setChecking(true);
    setError('');
    try {
      await signInPasscode(passcode.trim());
      navigate('/dashboard');
    } catch (e) {
      setError(e.status === 401 ? 'That passcode was not accepted.' : e.message);
      setChecking(false);
    }
  };

  const account = async (event) => {
    event.preventDefault();
    setChecking(true);
    setAccountError('');
    try {
      await signInAccount(email.trim(), password, tab === 'register');
      navigate('/dashboard');
    } catch (e) {
      setAccountError(e.status === 401 ? 'The API did not accept this sign-in.' : e.code ? signInMessage(e) : e.message);
      setChecking(false);
    }
  };
  const canSignIn = Boolean(API_BASE) && FIREBASE_ENABLED;

  const isSignIn = tab === 'signin';
  return (
    <div className="login">
      <aside className="login-side">
        <Link to="/" className="brand">
          <span className="brand-mark" style={{ width: 36, height: 36, borderRadius: 10 }}><Icon name="logo" size={20} stroke={2.2} /></span>
          <span className="brand-name" style={{ fontSize: 24 }}>QuoteLens</span>
        </Link>
        <div className="stack" style={{ gap: 16, maxWidth: 440 }}>
          <h1 style={{ fontSize: 36, lineHeight: 1.15 }}>See every countertop quote on one screen.</h1>
          <p style={{ fontSize: 17, lineHeight: 1.6, color: 'var(--blue-100)' }}>Your uploaded estimates, extracted details, and saved comparisons stay in your account.</p>
          <div className="stack" style={{ gap: 10, marginTop: 8 }}>
            {POINTS.map((p) => (
              <span key={p} className="row" style={{ gap: 10, fontSize: 15, color: '#E0E7FF', flexWrap: 'nowrap' }}>
                <Icon name="check" stroke={2.5} style={{ color: 'var(--blue-300)', flex: 'none' }} />{p}
              </span>
            ))}
          </div>
        </div>
        <p style={{ fontSize: 13, color: 'var(--blue-200)' }}>INST347 Cloud Computing project</p>
      </aside>

      <main className="login-main">
        <div className="card login-card">
          <div role="tablist" aria-label="Account" className="login-tabs">
            <button type="button" role="tab" aria-selected={isSignIn} onClick={() => setTab('signin')}>Sign in</button>
            <button type="button" role="tab" aria-selected={!isSignIn} onClick={() => setTab('register')}>Create account</button>
          </div>

          <div role="tabpanel" className="stack" style={{ gap: 14 }}>
            <div className="stack" style={{ gap: 6 }}>
              <h2 style={{ fontSize: 24, color: 'var(--navy)' }}>{isSignIn ? 'Welcome back' : 'Create your account'}</h2>
              <p style={{ fontSize: 15, color: 'var(--slate-600)' }}>
                {isSignIn ? 'Sign in to see your quote comparisons.' : 'Free to start. Your quotes stay private to your account.'}
              </p>
            </div>
            {canSignIn && (
              <form className="stack" style={{ gap: 8 }} onSubmit={account}>
                <label htmlFor="email" className="small strong">Email</label>
                <input id="email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} style={field} />
                <label htmlFor="password" className="small strong">Password</label>
                <input id="password" type="password" required minLength={6} autoComplete={isSignIn ? 'current-password' : 'new-password'} value={password} onChange={(e) => setPassword(e.target.value)} style={field} />
                {accountError && <p className="small" role="alert" style={{ color: 'var(--red)' }}>{accountError}</p>}
                <button type="submit" className="btn btn-lg btn-primary" disabled={checking}>{isSignIn ? 'Sign in' : 'Create account'}</button>
              </form>
            )}
            <p className="notice notice-plain" style={{ fontSize: 13 }}>
              <Icon name="lock" />
              <span>{canSignIn ? 'Firebase handles your password. QuoteLens never stores it.' : 'Sign-in is still being set up. Until it is ready, use the demo account below.'}</span>
            </p>
          </div>

          <div className="row" style={{ gap: 12, color: 'var(--slate-500)', fontSize: 13, flexWrap: 'nowrap' }}>
            <span style={{ flex: 1, height: 1, background: 'var(--slate-200)' }} />or<span style={{ flex: 1, height: 1, background: 'var(--slate-200)' }} />
          </div>
          {API_BASE && (
            <form className="stack" style={{ gap: 8 }} onSubmit={enter}>
              <label htmlFor="demo-passcode" className="small strong">Class demo passcode</label>
              <input id="demo-passcode" type="password" autoComplete="off" value={passcode} onChange={(e) => setPasscode(e.target.value)} style={field} />
              {error && <p className="small" role="alert" style={{ color: 'var(--red)' }}>{error}</p>}
              <button type="submit" className="btn btn-lg btn-primary" disabled={!passcode.trim() || checking}>{checking ? 'Checking…' : 'Use the live app'}</button>
              <p className="small muted">Temporary. PDFs are uploaded to Azure and read there. Everyone with the passcode sees the same data, so use sample quotes only.</p>
            </form>
          )}
          <button type="button" className="btn btn-lg btn-dark" onClick={demo}><Icon name="user" />Continue as Demo User</button>
          <p className="small muted" style={{ lineHeight: 1.5 }}>The demo account runs in this browser with sample extraction. Nothing you upload leaves your computer.</p>
          {API_BASE && DEV_USER && (
            <button type="button" className="btn btn-secondary" onClick={dev}>Use the local API as “{DEV_USER}”</button>
          )}
        </div>
      </main>
    </div>
  );
}
