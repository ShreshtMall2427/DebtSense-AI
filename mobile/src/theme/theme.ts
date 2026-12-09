export interface ThemeColors {
  primary: string;
  secondary: string;
  background: string;
  surface: string;
  surfaceElevated: string;
  text: string;
  textMuted: string;
  border: string;
  critical: string;
  warning: string;
  success: string;
  infoBg: string;
}

export const lightTheme: ThemeColors = {
  primary: '#101828',
  secondary: '#2563EB',
  background: '#F8FAFC',
  surface: '#FFFFFF',
  surfaceElevated: '#F1F5F9',
  text: '#0F172A',
  textMuted: '#64748B',
  border: '#E2E8F0',
  critical: '#DC2626',
  warning: '#D97706',
  success: '#16A34A',
  infoBg: '#EFF6FF',
};

export const darkTheme: ThemeColors = {
  primary: '#101828',
  secondary: '#3B82F6',
  background: '#0B1120',
  surface: '#111827',
  surfaceElevated: '#1E293B',
  text: '#F8FAFC',
  textMuted: '#94A3B8',
  border: '#1F2937',
  critical: '#EF4444',
  warning: '#F59E0B',
  success: '#22C55E',
  infoBg: '#1E3A8A',
};

export const spacing = {
  xs: 4,
  sm: 8,
  md: 12,
  lg: 16,
  xl: 24,
  xxl: 32,
};

export const radius = {
  sm: 6,
  md: 10,
  lg: 14,
  full: 999,
};
