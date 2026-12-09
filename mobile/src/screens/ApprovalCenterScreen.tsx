import React, { useState } from 'react';
import { Alert, FlatList, StyleSheet, Text, TextInput, View } from 'react-native';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../services/api';
import { useAuthStore } from '../store/useAuthStore';
import { Card, PrimaryButton, StatusBadge, useThemeColors } from '../components/UI';
import { Recommendation } from '../types/api';
import { spacing } from '../theme/theme';

export function ApprovalCenterScreen() {
  const colors = useThemeColors();
  const user = useAuthStore((s) => s.user);
  const isManager = user?.role_name === 'manager';
  const queryClient = useQueryClient();
  const [commentsMap, setCommentsMap] = useState<Record<string, string>>({});

  const { data: recs = [], refetch, isFetching } = useQuery({
    queryKey: ['recommendations'],
    queryFn: async () => (await api.get<Recommendation[]>('/recommendations')).data,
  });

  const decisionMutation = useMutation({
    mutationFn: async ({ id, action }: { id: string; action: 'approve' | 'reject' | 'request-info' }) =>
      (await api.post(`/recommendations/${id}/${action}`, { comments: commentsMap[id] || '' })).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
      Alert.alert('Recorded', 'Decision saved to immutable audit history.');
    },
    onError: (e: any) => Alert.alert('Forbidden', e?.response?.data?.detail || 'Action failed'),
  });

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <FlatList
        data={recs}
        keyExtractor={(item) => item.id}
        refreshing={isFetching}
        onRefresh={refetch}
        ListEmptyComponent={
          <Card>
            <Text style={{ color: colors.textMuted }}>No refactoring recommendations awaiting review.</Text>
          </Card>
        }
        renderItem={({ item }) => (
          <Card>
            <View style={styles.rowBetween}>
              <StatusBadge label={`CI Gate: ${item.ci_gate_status}`} tone={item.ci_gate_status === 'passed' ? 'success' : 'warning'} />
              <StatusBadge
                label={item.approval_status}
                tone={
                  item.approval_status === 'approved'
                    ? 'success'
                    : item.approval_status === 'rejected'
                    ? 'critical'
                    : 'warning'
                }
              />
            </View>
            <Text style={[styles.title, { color: colors.text }]}>{item.title}</Text>
            <Text style={{ color: colors.textMuted, fontSize: 12, marginTop: 4 }}>{item.rationale}</Text>
            {!!item.proposed_patch && (
              <View style={[styles.codeBox, { backgroundColor: colors.surfaceElevated }]}>
                <Text style={{ color: colors.text, fontFamily: 'monospace', fontSize: 11 }}>
                  {item.proposed_patch}
                </Text>
              </View>
            )}

            {isManager && item.approval_status === 'pending' && (
              <View style={{ marginTop: 12 }}>
                <TextInput
                  style={[styles.input, { color: colors.text, borderColor: colors.border }]}
                  placeholder="Manager review comments..."
                  placeholderTextColor={colors.textMuted}
                  value={commentsMap[item.id] || ''}
                  onChangeText={(txt) => setCommentsMap((prev) => ({ ...prev, [item.id]: txt }))}
                />
                <View style={styles.btnRow}>
                  <View style={{ flex: 1 }}>
                    <PrimaryButton
                      title="Approve"
                      onPress={() => decisionMutation.mutate({ id: item.id, action: 'approve' })}
                    />
                  </View>
                  <View style={{ flex: 1 }}>
                    <PrimaryButton
                      title="Reject"
                      variant="danger"
                      onPress={() => decisionMutation.mutate({ id: item.id, action: 'reject' })}
                    />
                  </View>
                </View>
              </View>
            )}
          </Card>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: spacing.lg },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  title: { fontSize: 15, fontWeight: '700', marginTop: 8 },
  codeBox: { padding: 10, borderRadius: 6, marginTop: 8 },
  input: { borderWidth: 1, borderRadius: 8, padding: 8, marginBottom: 8, fontSize: 13 },
  btnRow: { flexDirection: 'row', gap: 10 },
});
