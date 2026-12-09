import React from 'react';
import { Alert, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useQuery } from '@tanstack/react-query';
import { api, API_BASE_URL } from '../services/api';
import { useAuthStore } from '../store/useAuthStore';
import { Card, MetricTile, PrimaryButton, StatusBadge, useThemeColors } from '../components/UI';
import { OrgAnalytics } from '../types/api';
import { spacing } from '../theme/theme';

export function AnalyticsScreen() {
  const colors = useThemeColors();
  const user = useAuthStore((s) => s.user);
  const isManager = user?.role_name === 'manager';

  const { data } = useQuery({
    queryKey: ['org-analytics'],
    queryFn: async () => (await api.get<OrgAnalytics>('/analytics/organization')).data,
    enabled: isManager,
  });

  if (!isManager) {
    return (
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        <Card>
          <Text style={{ color: colors.text, fontWeight: '700' }}>Restricted Access</Text>
          <Text style={{ color: colors.textMuted, marginTop: 6 }}>
            Organization-wide analytics and exports are restricted to Manager accounts.
          </Text>
        </Card>
      </View>
    );
  }

  return (
    <ScrollView style={[styles.container, { backgroundColor: colors.background }]}>
      <Text style={[styles.header, { color: colors.text }]}>Organization Analytics & Reports</Text>

      {data && (
        <>
          <View style={styles.grid}>
            <MetricTile label="Total Debt Items" value={data.total_debt_items} />
            <MetricTile label="High Priority" value={data.high_priority_debt} accent={colors.critical} />
            <MetricTile label="Medium Priority" value={data.medium_priority_debt} accent={colors.warning} />
            <MetricTile label="Low Priority" value={data.low_priority_debt} accent={colors.success} />
          </View>

          <Card style={{ marginTop: spacing.md }}>
            <Text style={[styles.sectionTitle, { color: colors.text }]}>Project-wise Health</Text>
            {data.project_health.map((ph) => (
              <View key={ph.project_id} style={[styles.rowBetween, { paddingVertical: 8 }]}>
                <Text style={{ color: colors.text, fontWeight: '600' }}>{ph.name}</Text>
                <StatusBadge
                  label={`${ph.health} (${ph.debt_score})`}
                  tone={ph.health === 'critical' ? 'critical' : ph.health === 'warning' ? 'warning' : 'success'}
                />
              </View>
            ))}
          </Card>

          <Card>
            <Text style={[styles.sectionTitle, { color: colors.text }]}>Export Reports</Text>
            <View style={{ flexDirection: 'row', gap: 10 }}>
              <View style={{ flex: 1 }}>
                <PrimaryButton
                  title="Export PDF"
                  onPress={() => Alert.alert('PDF Export', `Endpoint ready: ${API_BASE_URL}/analytics/export?format=pdf`)}
                />
              </View>
              <View style={{ flex: 1 }}>
                <PrimaryButton
                  title="Export Excel"
                  variant="outline"
                  onPress={() => Alert.alert('Excel Export', `Endpoint ready: ${API_BASE_URL}/analytics/export?format=xlsx`)}
                />
              </View>
            </View>
          </Card>
        </>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: spacing.lg },
  header: { fontSize: 18, fontWeight: '700', marginBottom: spacing.md },
  grid: { flexDirection: 'row', flexWrap: 'wrap', marginHorizontal: -4 },
  sectionTitle: { fontSize: 15, fontWeight: '700', marginBottom: 8 },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
});
