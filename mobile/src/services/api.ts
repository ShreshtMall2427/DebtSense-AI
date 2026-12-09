import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import Constants from 'expo-constants';
import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

function resolveDefaultApiUrl(): string {
  if (Platform.OS === 'web') {
    return 'http://127.0.0.1:8000/api/v1';
  }
  const hostUri = Constants.expoConfig?.hostUri;
  if (hostUri) {
    const host = hostUri.split(':')[0];
    if (host && host !== 'localhost' && host !== '127.0.0.1') {
      return `http://${host}:8000/api/v1`;
    }
  }
  return Platform.OS === 'android'
    ? 'http://10.0.2.2:8000/api/v1'
    : 'http://127.0.0.1:8000/api/v1';
}

export const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL || resolveDefaultApiUrl();

const ACCESS_KEY = 'tdi_access_token';
const REFRESH_KEY = 'tdi_refresh_token';

const webStorage = () => (globalThis as any).localStorage;

export async function saveTokens(access: string, refresh: string): Promise<void> {
  if (Platform.OS === 'web') {
    webStorage()?.setItem(ACCESS_KEY, access);
    webStorage()?.setItem(REFRESH_KEY, refresh);
    return;
  }
  await SecureStore.setItemAsync(ACCESS_KEY, access);
  await SecureStore.setItemAsync(REFRESH_KEY, refresh);
}

export async function getAccessToken(): Promise<string | null> {
  if (Platform.OS === 'web') {
    return webStorage()?.getItem(ACCESS_KEY) ?? null;
  }
  return SecureStore.getItemAsync(ACCESS_KEY);
}

export async function getRefreshToken(): Promise<string | null> {
  if (Platform.OS === 'web') {
    return webStorage()?.getItem(REFRESH_KEY) ?? null;
  }
  return SecureStore.getItemAsync(REFRESH_KEY);
}

export async function clearTokens(): Promise<void> {
  if (Platform.OS === 'web') {
    webStorage()?.removeItem(ACCESS_KEY);
    webStorage()?.removeItem(REFRESH_KEY);
    return;
  }
  await SecureStore.deleteItemAsync(ACCESS_KEY);
  await SecureStore.deleteItemAsync(REFRESH_KEY);
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 20000,
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use(async (config: InternalAxiosRequestConfig) => {
  const token = await getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let isRefreshing = false;

api.interceptors.response.use(
  (res) => res,
  async (error: AxiosError) => {
    const original = error.config as InternalAxiosRequestConfig & { _retry?: boolean };
    if (error.response?.status === 401 && original && !original._retry) {
      original._retry = true;
      if (!isRefreshing) {
        isRefreshing = true;
        try {
          const refresh = await getRefreshToken();
          if (refresh) {
            const resp = await axios.post(`${API_BASE_URL}/auth/refresh`, { refresh_token: refresh });
            await saveTokens(resp.data.access_token, resp.data.refresh_token);
            original.headers.Authorization = `Bearer ${resp.data.access_token}`;
            isRefreshing = false;
            return api(original);
          }
        } catch {
          await clearTokens();
        }
        isRefreshing = false;
      }
    }
    return Promise.reject(error);
  }
);
