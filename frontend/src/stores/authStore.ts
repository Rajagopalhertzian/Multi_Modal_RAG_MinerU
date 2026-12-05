import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface User {
  id: string;
  name: string;
  email: string;
  role: string;
}

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  initializeAuth: () => Promise<void>;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      token: null,
      isAuthenticated: false,

      login: async (email: string, password: string) => {
        // Demo mode: accept any credentials
        const mockUser: User = {
          id: '1',
          name: email.split('@')[0],
          email,
          role: 'admin',
        };
        const mockToken = 'demo-token-' + Date.now();

        localStorage.setItem('auth_token', mockToken);
        set({ user: mockUser, token: mockToken, isAuthenticated: true });
      },

      logout: () => {
        localStorage.removeItem('auth_token');
        set({ user: null, token: null, isAuthenticated: false });
      },

      initializeAuth: async () => {
        const token = localStorage.getItem('auth_token');
        if (token) {
          // In a real app, validate token with backend
          const mockUser: User = {
            id: '1',
            name: 'Demo User',
            email: 'demo@example.com',
            role: 'admin',
          };
          set({ user: mockUser, token, isAuthenticated: true });
        }
      },
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({ token: state.token }),
    }
  )
);