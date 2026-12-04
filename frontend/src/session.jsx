import { createContext, useCallback, useContext, useMemo, useState } from 'react';
import { apiFor, API_BASE, DEV_USER } from './api/index.js';
import { signInWithEmail, signOutFirebase } from './auth/firebase.js';

const KEY = 'quotelens.session';
const SessionContext = createContext(null);

function readSession() {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) || 'null');
    if (saved?.mode === 'demo' || (saved?.mode === 'live' && API_BASE)) return saved;
  } catch {
    // Blocked storage: start signed out.
  }
  return null;
}

function writeSession(session) {
  try {
    if (session) localStorage.setItem(KEY, JSON.stringify(session));
    else localStorage.removeItem(KEY);
  } catch {
    // Blocked storage: the session lasts until the tab closes.
  }
}

export function SessionProvider({ children }) {
  const [session, setSession] = useState(readSession);

  const update = useCallback((next) => {
    writeSession(next);
    setSession(next);
  }, []);

  const value = useMemo(() => ({
    session,
    api: session ? apiFor(session) : null,
    signInDemo: () => update({ mode: 'demo', userId: 'demo-user', name: 'Demo User', email: '', since: new Date().toISOString() }),
    signInDev: () => update({ mode: 'live', userId: DEV_USER, devUser: DEV_USER, name: DEV_USER, email: '', since: new Date().toISOString() }),
    signInPasscode: async (passcode) => {
      const next = { mode: 'live', userId: 'demo-shared', passcode, name: 'Class Demo', email: '', since: new Date().toISOString() };
      await apiFor(next).listQuotes(); // throws if the API rejects the passcode
      update(next);
    },
    signInAccount: async (email, password, create) => {
      const user = await signInWithEmail(email, password, { create });
      const next = { mode: 'live', provider: 'firebase', userId: `fb_${user.uid}`, name: user.name, email: user.email, since: new Date().toISOString() };
      await apiFor(next).listQuotes(); // throws if the API does not accept the sign-in
      update(next);
    },
    updateProfile: (changes) => update({ ...session, ...changes }),
    signOut: () => {
      if (session?.provider === 'firebase') signOutFirebase();
      update(null);
    },
  }), [session, update]);

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export const useSession = () => useContext(SessionContext);
