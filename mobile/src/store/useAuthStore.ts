import { create } from 'zustand';
import { api, clearTokens, getAccessToken, saveTokens } from '../services/api';
import { TokenResponse, User } from '../types/api';

interface AuthState {
  user: User | null;
  isHydrated: boolean;
  isDarkMode: boolean;
  setThemeDark: (dark: boolean) => void;
  bootstrapSession: () => Promise<void>;
  login: (email: string, password: string, mfaCode?: string) => Promise<User>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isHydrated: false,
  isDarkMode: false,

  setThemeDark: (dark) => set({ isDarkMode: dark }),

  bootstrapSession: async () => {
    try {
      const token = await getAccessToken();
      if (!token) {
        set({ user: null, isHydrated: true });
        return;
      }
      const res = await api.get<User>('/users/me');
      set({ user: res.data, isHydrated: true });
    } catch {
      await clearTokens();
      set({ user: null, isHydrated: true });
    }
  },

  login: async (email, password, mfaCode) => {
    const res = await api.post<TokenResponse>('/auth/login', {
      email,
      password,
      mfa_code: mfaCode || undefined,
    });
    await saveTokens(res.data.access_token, res.data.refresh_token);
    set({ user: res.data.user });
    return res.data.user;
  },

  logout: async () => {
    try {
      await api.post('/auth/logout');
    } catch {
      // Ignore network errors during logout cleanup
    } finally {
      await clearTokens();
      set({ user: null });
    }
  },

  refreshProfile: async () => {
    const res = await api.get<User>('/users/me');
    set({ user: res.data });
  },
}));
