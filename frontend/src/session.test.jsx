import { renderToString } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

const listQuotes = vi.fn(async () => []);
const signInWithEmail = vi.fn(async () => ({ uid: 'u1', name: 'a@example.com', email: 'a@example.com' }));
vi.mock('./api/index.js', () => ({ apiFor: () => ({ listQuotes }), API_BASE: 'https://api.test/api', DEV_USER: '' }));
vi.mock('./auth/firebase.js', () => ({ signInWithEmail, signOutFirebase: vi.fn() }));

const { SessionProvider, useSession } = await import('./session.jsx');

function sessionValue() {
  let value;
  const Probe = () => { value = useSession(); return null; };
  renderToString(<SessionProvider><Probe /></SessionProvider>);
  return value;
}

describe('sign-in', () => {
  it('creates the account, then checks that the API accepts it', async () => {
    await sessionValue().signInAccount('a@example.com', 'test-only-password', true);
    expect(signInWithEmail).toHaveBeenCalledWith('a@example.com', 'test-only-password', { create: true });
    expect(listQuotes).toHaveBeenCalled();
  });
});
