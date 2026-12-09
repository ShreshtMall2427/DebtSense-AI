import React, { useState } from 'react';
import {
  Alert,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  Switch,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { Controller, useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { api } from '../services/api';
import { useAuthStore } from '../store/useAuthStore';
import { Card, PrimaryButton, useThemeColors } from '../components/UI';
import { spacing } from '../theme/theme';

const loginSchema = z.object({
  email: z.string().email('Enter a valid company email'),
  password: z.string().min(1, 'Password is required'),
});

type LoginForm = z.infer<typeof loginSchema>;

export function LoginScreen() {
  const colors = useThemeColors();
  const login = useAuthStore((s) => s.login);
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [loading, setLoading] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);

  const {
    control,
    handleSubmit,
    getValues,
    formState: { errors },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '' },
  });

  const onSubmit = async (data: LoginForm) => {
    setLoading(true);
    setAuthError(null);
    try {
      await login(data.email.trim(), data.password);
    } catch (err: any) {
      const msg =
        err?.response?.data?.detail ||
        'Unable to sign in. Check credentials and ensure the backend is running on port 8000.';
      setAuthError(msg);
      Alert.alert('Authentication Failed', msg);
    } finally {
      setLoading(false);
    }
  };

  const handleForgotPassword = async () => {
    const email = getValues('email').trim();
    if (!email) {
      Alert.alert('Forgot Password', 'Enter your company email first.');
      return;
    }
    try {
      await api.post('/auth/forgot-password', { email });
      Alert.alert('Reset Requested', 'If your account exists, reset instructions were sent.');
    } catch {
      Alert.alert('Error', 'Unable to process reset request right now.');
    }
  };

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      style={[styles.container, { backgroundColor: colors.background }]}
    >
      <ScrollView contentContainerStyle={styles.scroll}>
        <View style={styles.header}>
          <View style={styles.badge}>
            <Text style={styles.badgeText}>TD</Text>
          </View>
          <Text style={[styles.title, { color: colors.text }]}>TechDebt Intelligence</Text>
          <Text style={[styles.subtitle, { color: colors.textMuted }]}>
            Sign in with your corporate engineering credentials
          </Text>
        </View>

        <Card>
          <Text style={[styles.label, { color: colors.text }]}>Company Email</Text>
          <Controller
            control={control}
            name="email"
            render={({ field: { onChange, value } }) => (
              <TextInput
                style={[styles.input, { color: colors.text, borderColor: colors.border }]}
                placeholder="name@company.com"
                placeholderTextColor={colors.textMuted}
                autoCapitalize="none"
                keyboardType="email-address"
                value={value}
                onChangeText={onChange}
              />
            )}
          />
          {errors.email && <Text style={[styles.error, { color: colors.critical }]}>{errors.email.message}</Text>}

          <Text style={[styles.label, { color: colors.text }]}>Password</Text>
          <View style={styles.passwordRow}>
            <Controller
              control={control}
              name="password"
              render={({ field: { onChange, value } }) => (
                <TextInput
                  style={[styles.input, { flex: 1, color: colors.text, borderColor: colors.border }]}
                  placeholder="Enter password"
                  placeholderTextColor={colors.textMuted}
                  secureTextEntry={!showPassword}
                  value={value}
                  onChangeText={onChange}
                />
              )}
            />
            <TouchableOpacity onPress={() => setShowPassword((v) => !v)} style={styles.toggleBtn}>
              <Text style={{ color: colors.secondary, fontWeight: '600' }}>
                {showPassword ? 'Hide' : 'Show'}
              </Text>
            </TouchableOpacity>
          </View>
          {errors.password && (
            <Text style={[styles.error, { color: colors.critical }]}>{errors.password.message}</Text>
          )}

          <View style={styles.rowBetween}>
            <View style={styles.rowCenter}>
              <Switch value={rememberMe} onValueChange={setRememberMe} />
              <Text style={{ color: colors.textMuted, marginLeft: 8, fontSize: 13 }}>Remember me</Text>
            </View>
            <TouchableOpacity onPress={handleForgotPassword}>
              <Text style={{ color: colors.secondary, fontSize: 13, fontWeight: '600' }}>
                Forgot password?
              </Text>
            </TouchableOpacity>
          </View>

          {authError && (
            <Text style={[styles.error, { color: colors.critical, marginTop: spacing.md }]}>
              {authError}
            </Text>
          )}

          <View style={{ marginTop: spacing.lg }}>
            <PrimaryButton
              title={loading ? 'Signing in...' : 'Sign In'}
              onPress={handleSubmit(onSubmit)}
              disabled={loading}
            />
          </View>
        </Card>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  scroll: { flexGrow: 1, justifyContent: 'center', padding: spacing.xl },
  header: { alignItems: 'center', marginBottom: spacing.xl },
  badge: {
    width: 56,
    height: 56,
    borderRadius: 14,
    backgroundColor: '#101828',
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 12,
  },
  badgeText: { color: '#FFFFFF', fontSize: 22, fontWeight: '800' },
  title: { fontSize: 22, fontWeight: '700' },
  subtitle: { fontSize: 13, marginTop: 4, textAlign: 'center' },
  label: { fontSize: 13, fontWeight: '600', marginBottom: 6, marginTop: 10 },
  input: {
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
  },
  passwordRow: { flexDirection: 'row', alignItems: 'center' },
  toggleBtn: { paddingHorizontal: 12, paddingVertical: 10 },
  error: { fontSize: 12, marginTop: 4 },
  rowBetween: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: spacing.md,
  },
  rowCenter: { flexDirection: 'row', alignItems: 'center' },
});
