import React from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { useQuery } from '@tanstack/react-query';
import { api } from '../services/api';
import { Card, StatusBadge, useThemeColors } from '../components/UI';
import { AnalysisRun, Recommendation } from '../types/api';
import { spacing } from '../theme/theme';

export function AiAgentsScreen({ route }: any) {
  const { projectId, projectName } = route.params;
  const colors = useThemeColors();

  const runsQuery = useQuery({
    queryKey: ['analyses', projectId],
    queryFn: async () => (await api.get<AnalysisRun[]>(`/projects/${projectId}/analysis`)).data,
  });

  const latestRun = (runsQuery.data || [])[0];

  const resultsQuery = useQuery({
    queryKey: ['analysis-results', latestRun?.id],
    queryFn: async () => (await api.get<any>(`/analysis/${latestRun!.id}/results`)).data,
    enabled: !!latestRun?.id,
  });

  const recsQuery = useQuery({
    queryKey: ['recommendations'],
    queryFn: async () => (await api.get<Recommendation[]>('/recommendations')).data,
  });

  const projectRecs = (recsQuery.data || []).filter((r) => r.project_id === projectId);
  const agents: Array<any> = resultsQuery.data?.agent_executions || [];

  return (
    <ScrollView style={[styles.container, { backgroundColor: colors.background }]}>
      <Text style={[styles.header, { color: colors.text }]}>{projectName} • AI Agents</Text>

      <Card>
        <Text style={[styles.sectionTitle, { color: colors.text }]}>Three-Agent Pipeline Status</Text>
        {agents.length === 0 ? (
          <Text style={{ color: colors.textMuted, fontSize: 13 }}>No agent executions yet.</Text>
        ) : (
          agents.map((ag) => (
            <View key={ag.id} style={[styles.agentRow, { borderBottomColor: colors.border }]}>
              <View style={{ flex: 1 }}>
                <Text style={{ color: colors.text, fontWeight: '700' }}>
                  {ag.agent_name.replace('_', ' ').toUpperCase()}
                </Text>
                <Text style={{ color: colors.textMuted, fontSize: 12 }}>
                  Provider: {ag.provider} • {ag.duration_ms} ms
                </Text>
              </View>
              <StatusBadge label="Completed" tone="success" />
            </View>
          ))
        )}
      </Card>

      {projectRecs.map((rec) => (
        <Card key={rec.id}>
          <View style={styles.rowBetween}>
            <StatusBadge label="AI Suggestion" tone="info" />
            <StatusBadge
              label={`Decision: ${rec.approval_status}`}
              tone={
                rec.approval_status === 'approved'
                  ? 'success'
                  : rec.approval_status === 'rejected'
                  ? 'critical'
                  : 'warning'
              }
            />
          </View>
          <Text style={[styles.recTitle, { color: colors.text }]}>{rec.title}</Text>
          <Text style={{ color: colors.textMuted, fontSize: 12, marginTop: 4 }}>{rec.rationale}</Text>
          <Text style={{ color: colors.text, fontSize: 13, marginTop: 8 }}>
            Benefits: {rec.expected_benefits}
          </Text>
          <Text style={{ color: colors.warning, fontSize: 12, marginTop: 4 }}>
            Risks: {rec.potential_risks}
          </Text>
        </Card>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: spacing.lg },
  header: { fontSize: 18, fontWeight: '700', marginBottom: spacing.md },
  sectionTitle: { fontSize: 15, fontWeight: '700', marginBottom: 8 },
  agentRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: 10, borderBottomWidth: 1 },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  recTitle: { fontSize: 15, fontWeight: '700', marginTop: 8 },
});
