import React from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { useQuery } from '@tanstack/react-query';
import { api } from '../services/api';
import { Card, MetricTile, StatusBadge, useThemeColors } from '../components/UI';
import { AnalysisRun, DebtItem } from '../types/api';
import { spacing } from '../theme/theme';

export function TechnicalDebtAnalysisScreen({ route }: any) {
  const { projectId, projectName } = route.params;
  const colors = useThemeColors();

  const runsQuery = useQuery({
    queryKey: ['analyses', projectId],
    queryFn: async () => (await api.get<AnalysisRun[]>(`/projects/${projectId}/analysis`)).data,
  });

  const latestRun = (runsQuery.data || [])[0];

  const resultsQuery = useQuery({
    queryKey: ['analysis-results', latestRun?.id],
    queryFn: async () => (await api.get<{ analysis: AnalysisRun; debt_items: DebtItem[] }>(`/analysis/${latestRun!.id}/results`)).data,
    enabled: !!latestRun?.id,
  });

  const items = resultsQuery.data?.debt_items || [];

  return (
    <ScrollView style={[styles.container, { backgroundColor: colors.background }]}>
      <Text style={[styles.header, { color: colors.text }]}>{projectName} • Technical Debt</Text>

      {!latestRun ? (
        <Card>
          <Text style={{ color: colors.textMuted }}>
            No analysis runs recorded yet. A Manager can trigger the Python AI pipeline from Repositories.
          </Text>
        </Card>
      ) : (
        <>
          <View style={styles.grid}>
            <MetricTile label="Total Functions" value={latestRun.total_functions} />
            <MetricTile label="High Complexity" value={latestRun.high_complexity_functions} accent={colors.critical} />
            <MetricTile label="Code Smells" value={latestRun.code_smells} accent={colors.warning} />
            <MetricTile label="Duplicate Blocks" value={latestRun.duplicate_code_blocks} />
            <MetricTile label="Dead Code Items" value={latestRun.dead_code_items} />
            <MetricTile label="Maintainability" value={`${latestRun.maintainability_index}%`} accent={colors.success} />
            <MetricTile label="Avg Complexity" value={latestRun.cyclomatic_complexity_avg} />
            <MetricTile label="Test Coverage" value={`${latestRun.test_coverage}%`} accent={colors.secondary} />
          </View>

          <Card style={{ marginTop: spacing.md }}>
            <Text style={[styles.sectionTitle, { color: colors.text }]}>
              Debt Priority Score: {latestRun.debt_priority_score} / 100
            </Text>
            <View style={[styles.barTrack, { backgroundColor: colors.surfaceElevated }]}>
              <View
                style={[
                  styles.barFill,
                  {
                    width: `${Math.min(100, latestRun.debt_priority_score)}%`,
                    backgroundColor:
                      latestRun.debt_priority_score >= 65
                        ? colors.critical
                        : latestRun.debt_priority_score >= 35
                        ? colors.warning
                        : colors.success,
                  },
                ]}
              />
            </View>
            <Text style={{ color: colors.textMuted, fontSize: 12, marginTop: 8 }}>
              LOC: {latestRun.lines_of_code} • Function Coverage: {latestRun.function_coverage}% • CI Gate:{' '}
              {latestRun.ci_gate_passed ? 'PASSED' : 'REVIEW'}
            </Text>
          </Card>

          {items.map((item) => (
            <Card key={item.id}>
              <View style={styles.rowBetween}>
                <Text style={{ color: colors.text, fontWeight: '700', flex: 1 }}>{item.function_name}</Text>
                <StatusBadge
                  label={`${item.severity} (${item.priority_score})`}
                  tone={item.severity === 'HIGH' ? 'critical' : item.severity === 'MEDIUM' ? 'warning' : 'success'}
                />
              </View>
              <Text style={{ color: colors.textMuted, fontSize: 12, marginTop: 4 }}>
                {item.file_path} • CC: {item.cyclomatic_complexity} • Churn: {item.git_churn_count}
              </Text>
              <Text style={{ color: colors.text, fontSize: 13, marginTop: 6 }}>{item.description}</Text>
            </Card>
          ))}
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
  barTrack: { height: 10, borderRadius: 5, overflow: 'hidden' },
  barFill: { height: 10, borderRadius: 5 },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
});
