import { createContext, type ReactNode, use, useEffect, useState } from 'react';

import { api, ApiError, onSignedOut, setTokens } from '@/services/api';
import { clearPending, loadTokens } from '@/services/storage';
import type { DeletionProof, GoogleLogin, User } from '@/types/api';

interface Registration {
  email: string;
  password: string;
  name: string;
  native_language: string;
  is_adult: boolean;
}

interface AuthValue {
  user: User | null;
  status: 'loading' | 'offline' | 'ready';
  retry: () => void;
  login: (email: string, password: string) => Promise<void>;
  loginWithGoogle: (details: GoogleLogin) => Promise<void>;
  register: (details: Registration) => Promise<void>;
  logout: () => Promise<void>;
  deleteAccount: (proof: DeletionProof) => Promise<void>;
  updateUser: (changes: Partial<Pick<User, 'name' | 'native_language'>>) => Promise<void>;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [status, setStatus] = useState<AuthValue['status']>('loading');
  const [tries, setTries] = useState(0);

  useEffect(() => onSignedOut(() => setUser(null)), []);

  useEffect(() => {
    let active = true;
    const restore = async () => {
      const tokens = await loadTokens();
      if (tokens) {
        await setTokens(tokens);
        const current = await api.me();
        if (active) setUser(current);
      }
    };
    restore()
      .then(() => active && setStatus('ready'))
      .catch((error: unknown) => {
        if (!active) return;
        const signedOut = error instanceof ApiError && error.status === 401;
        setStatus(signedOut ? 'ready' : 'offline');
      });
    return () => {
      active = false;
    };
  }, [tries]);

  const signOut = async () => {
    await clearPending();
    await setTokens(null);
    setUser(null);
  };

  const value: AuthValue = {
    user,
    status,
    retry: () => {
      setStatus('loading');
      setTries((count) => count + 1);
    },
    login: async (email, password) => {
      await setTokens(await api.login(email, password));
      setUser(await api.me());
    },
    loginWithGoogle: async (details) => {
      await setTokens(await api.google(details));
      setUser(await api.me());
    },
    register: async (details) => {
      await setTokens(await api.register(details));
      setUser(await api.me());
    },
    logout: async () => {
      await api.logout().catch(() => undefined);
      await signOut();
    },
    deleteAccount: async (proof) => {
      await api.deleteAccount(proof);
      await signOut();
    },
    updateUser: async (changes) => setUser(await api.updateMe(changes)),
  };

  return <AuthContext value={value}>{children}</AuthContext>;
}

export function useAuth(): AuthValue {
  const value = use(AuthContext);
  if (!value) throw new Error('useAuth must be used inside AuthProvider');
  return value;
}
