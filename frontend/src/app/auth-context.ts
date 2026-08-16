import { createContext } from 'react';
import type { User } from '../types';

export interface AuthContextValue {
  user: User | null;
  loading: boolean;
  signIn: (username: string, password: string) => Promise<void>;
  signUp: (username: string, password: string) => Promise<void>;
  signOut: () => void;
  sessionWarning: boolean;
  extendSession: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);
