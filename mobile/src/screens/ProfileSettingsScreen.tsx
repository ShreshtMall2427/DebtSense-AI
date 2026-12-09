import React, { useState } from 'react';
import { Alert, ScrollView, StyleSheet, Switch, Text, TextInput, View } from 'react-native';
import { api } from '../services/api';
import { useAuthStore } from '../store/useAuthStore';
import { Card, PrimaryButton, StatusBadge, useThemeColors } from '../components/UI';
import { spacing } from '../theme/theme';

export function ProfileSettingsScreen() {
  const colors = useThemeColors();
  const user = useAuthStore((s) => s.user);
  const isDarkMode = useAuthStore((s) => s.isDarkMode);
  const setThemeDark = useAuthStore((s) => s.setThemeDark);
  const refreshProfile = useAuthStore((s) => s.refreshProfile);
  const logout = useAuthStore((s) => s.logout);

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [department, setDepartment] = useState(user?.department || '');

  const saveProfile = async () => {
    try {
      await api.patch('/users/me', { full_name: fullName, department });
      await refreshProfile();
      Alert.alert('Saved', 'Personal profile updated.');
    } catch (e: any) {
      Alert.alert('Error', e?.response?.data?.detail || 'Update failed');
    }
  };

  return (
    <ScrollView style={[styles.container, { backgroundColor: colors.background }]}>
      <Card>
        <View style={styles.rowBetween}>
          <Text style={[styles.name, { color: colors.text }]}>{user?.full_name}</Text>
          <StatusBadge label={user?.is_active ? 'Active' : 'Inactive'} tone="success" />
        </View>
        <Text style={{ color: colors.textMuted, fontSize: 13, marginTop: 4 }}>{user?.email}</Text>
        <Text style={{ color: colors.textMuted, fontSize: 12, marginTop: 4 }}>
          Employee ID: {user?.employee_code} • Role: {user?.role_name.replace('_', ' ').toUpperCase()}
        </Text>
      </Card>

      <Card>
        <Text style={[styles.sectionTitle, { color: colors.text }]}>Update Personal Details</Text>
        <TextInput
          style={[styles.input, { color: colors.text, borderColor: colors.border }]}
          value={fullName}
          onChangeText={setFullName}
          placeholder="Full Name"
          placeholderTextColor={colors.textMuted}
        />
        <TextInput
          style={[styles.input, { color: colors.text, borderColor: colors.border }]}
          value={department}
          onChangeText={setDepartment}
          placeholder="Department"
          placeholderTextColor={colors.textMuted}
        />
        <PrimaryButton title="Save Profile" onPress={saveProfile} />
      </Card>

      <Card>
        <View style={styles.rowBetween}>
          <Text style={{ color: colors.text, fontWeight: '600' }}>Dark Theme</Text>
          <Switch value={isDarkMode} onValueChange={setThemeDark} />
        </View>
      </Card>

      <PrimaryButton title="Sign Out" variant="danger" onPress={logout} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: spacing.lg },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  name: { fontSize: 18, fontWeight: '700' },
  sectionTitle: { fontSize: 15, fontWeight: '700', marginBottom: 10 },
  input: { borderWidth: 1, borderRadius: 8, padding: 10, marginBottom: 10, fontSize: 14 },
});
