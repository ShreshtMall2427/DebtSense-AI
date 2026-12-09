import React from 'react';
import { StyleSheet, Text, TouchableOpacity, View, ViewStyle } from 'react-native';
import { darkTheme, lightTheme, radius, spacing } from '../theme/theme';
import { useAuthStore } from '../store/useAuthStore';

export function useThemeColors() {
  const isDark = useAuthStore((s) => s.isDarkMode);
  return isDark ? darkTheme : lightTheme;
}

export function Card({ children, style }: { children: React.ReactNode; style?: ViewStyle }) {
  const colors = useThemeColors();
  return (
    <View
      style={[
        styles.card,
        { backgroundColor: colors.surface, borderColor: colors.border },
        style,
      ]}
    >
      {children}
    </View>
  );
}

export function StatusBadge({
  label,
  tone = 'neutral',
}: {
  label: string;
  tone?: 'critical' | 'warning' | 'success' | 'info' | 'neutral';
}) {
  const colors = useThemeColors();
  const bgMap: Record<string, string> = {
    critical: '#FEE2E2',
    warning: '#FEF3C7',
    success: '#DCFCE7',
    info: '#DBEAFE',
    neutral: colors.surfaceElevated,
  };
  const fgMap: Record<string, string> = {
    critical: colors.critical,
    warning: colors.warning,
    success: colors.success,
    info: colors.secondary,
    neutral: colors.textMuted,
  };
  return (
    <View style={[styles.badge, { backgroundColor: bgMap[tone] }]}>
      <Text style={[styles.badgeText, { color: fgMap[tone] }]}>{label}</Text>
    </View>
  );
}

export function MetricTile({
  label,
  value,
  accent,
}: {
  label: string;
  value: string | number;
  accent?: string;
}) {
  const colors = useThemeColors();
  return (
    <View style={[styles.metricTile, { backgroundColor: colors.surface, borderColor: colors.border }]}>
      <Text style={[styles.metricValue, { color: accent || colors.text }]}>{value}</Text>
      <Text style={[styles.metricLabel, { color: colors.textMuted }]}>{label}</Text>
    </View>
  );
}

export function PrimaryButton({
  title,
  onPress,
  disabled,
  variant = 'primary',
}: {
  title: string;
  onPress: () => void;
  disabled?: boolean;
  variant?: 'primary' | 'danger' | 'outline';
}) {
  const colors = useThemeColors();
  const bg =
    variant === 'danger'
      ? colors.critical
      : variant === 'outline'
      ? 'transparent'
      : colors.secondary;
  const textColor = variant === 'outline' ? colors.secondary : '#FFFFFF';
  return (
    <TouchableOpacity
      onPress={onPress}
      disabled={disabled}
      style={[
        styles.button,
        {
          backgroundColor: bg,
          borderColor: variant === 'outline' ? colors.secondary : 'transparent',
          borderWidth: variant === 'outline' ? 1 : 0,
          opacity: disabled ? 0.5 : 1,
        },
      ]}
    >
      <Text style={[styles.buttonText, { color: textColor }]}>{title}</Text>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  card: {
    borderRadius: radius.md,
    borderWidth: 1,
    padding: spacing.lg,
    marginBottom: spacing.md,
  },
  badge: {
    paddingHorizontal: spacing.sm,
    paddingVertical: 3,
    borderRadius: radius.full,
    alignSelf: 'flex-start',
  },
  badgeText: {
    fontSize: 11,
    fontWeight: '700',
    textTransform: 'uppercase',
  },
  metricTile: {
    flex: 1,
    minWidth: '46%',
    borderRadius: radius.md,
    borderWidth: 1,
    padding: spacing.md,
    margin: spacing.xs,
  },
  metricValue: {
    fontSize: 22,
    fontWeight: '700',
  },
  metricLabel: {
    fontSize: 12,
    marginTop: 4,
  },
  button: {
    borderRadius: radius.md,
    paddingVertical: 12,
    paddingHorizontal: spacing.lg,
    alignItems: 'center',
    justifyContent: 'center',
  },
  buttonText: {
    fontSize: 14,
    fontWeight: '600',
  },
});
