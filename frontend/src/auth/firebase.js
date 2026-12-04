// Sign-in with Firebase Authentication. These three values identify the Firebase project and
// are public by design; they are not secrets. Without them, Google sign-in is hidden.
const config = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY || '',
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || '',
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID || '',
};

export const FIREBASE_ENABLED = Boolean(config.apiKey && config.authDomain && config.projectId);

let loading = null;

// Loaded only when needed, so demo mode doesn't download Firebase.
function load() {
  loading ??= Promise.all([import('firebase/app'), import('firebase/auth')]).then(([app, sdk]) => ({
    sdk,
    auth: sdk.getAuth(app.initializeApp(config)),
  }));
  return loading;
}

// Call before the click, so the popup opens straight from it and isn't blocked.
export const preloadFirebase = () => (FIREBASE_ENABLED ? load() : null);

export async function signInWithGoogle() {
  const { sdk, auth } = await load();
  const { user } = await sdk.signInWithPopup(auth, new sdk.GoogleAuthProvider());
  return { uid: user.uid, name: user.displayName || user.email || 'Signed in', email: user.email || '' };
}

export async function idToken() {
  const { auth } = await load();
  await auth.authStateReady();
  return auth.currentUser ? auth.currentUser.getIdToken() : '';
}

export async function signOutFirebase() {
  const { sdk, auth } = await load();
  await sdk.signOut(auth);
}
