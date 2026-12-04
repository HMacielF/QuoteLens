// Sign-in with Firebase Authentication. These values identify the Firebase project and
// are public by design; they are not secrets. Without them, Google sign-in is hidden.
const config = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY || '',
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || '',
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID || '',
  appId: import.meta.env.VITE_FIREBASE_APP_ID || '',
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

const userOf = (user) => ({ uid: user.uid, name: user.displayName || user.email || 'Signed in', email: user.email || '' });

// The password goes straight to Firebase. QuoteLens never stores it or sends it to its own API.
export async function signInWithEmail(email, password, { create = false } = {}) {
  const { sdk, auth } = await load();
  const start = create ? sdk.createUserWithEmailAndPassword : sdk.signInWithEmailAndPassword;
  const { user } = await start(auth, email, password);
  return userOf(user);
}

const MESSAGES = {
  'auth/invalid-credential': 'That email and password do not match an account.',
  'auth/email-already-in-use': 'That email already has an account. Sign in instead.',
  'auth/weak-password': 'Use a password with at least 6 characters.',
  'auth/invalid-email': 'Enter a valid email address.',
  'auth/too-many-requests': 'Too many attempts. Wait a few minutes and try again.',
  'auth/operation-not-allowed': 'Email sign-in is not turned on for this project yet.',
};
export const signInMessage = (error) => MESSAGES[error.code] || 'Sign-in did not finish. Try again.';

export async function idToken() {
  const { auth } = await load();
  await auth.authStateReady();
  return auth.currentUser ? auth.currentUser.getIdToken() : '';
}

export async function signOutFirebase() {
  const { sdk, auth } = await load();
  await sdk.signOut(auth);
}
