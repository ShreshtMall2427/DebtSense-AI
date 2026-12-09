import React from 'react';
import { Alert, FlatList, StyleSheet, Text, View } from 'react-native';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../services/api';
import { useAuthStore } from '../store/useAuthStore';
import { Card, PrimaryButton, StatusBadge, useThemeColors } from '../components/UI';
import { TaskItem } from '../types/api';
import { spacing } from '../theme/theme';

export function TasksScreen() {
  const colors = useThemeColors();
  const user = useAuthStore((s) => s.user);
  const isManager = user?.role_name === 'manager';
  const queryClient = useQueryClient();

  const { data: tasks = [], refetch, isFetching } = useQuery({
    queryKey: ['tasks'],
    queryFn: async () => (await api.get<TaskItem[]>('/tasks')).data,
  });

  const updateMutation = useMutation({
    mutationFn: async ({ id, status, notes }: { id: string; status: string; notes: string }) =>
      (await api.patch(`/tasks/${id}/status`, { status, progress_notes: notes })).data,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['tasks'] }),
    onError: (e: any) => Alert.alert('Error', e?.response?.data?.detail || 'Cannot update task'),
  });

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <FlatList
        data={tasks}
        keyExtractor={(item) => item.id}
        refreshing={isFetching}
        onRefresh={refetch}
        ListEmptyComponent={
          <Card>
            <Text style={{ color: colors.textMuted }}>No refactoring tasks assigned.</Text>
          </Card>
        }
        renderItem={({ item }) => (
          <Card>
            <View style={styles.rowBetween}>
              <StatusBadge
                label={item.priority}
                tone={item.priority === 'HIGH' ? 'critical' : item.priority === 'MEDIUM' ? 'warning' : 'success'}
              />
              <StatusBadge label={item.status} tone="info" />
            </View>
            <Text style={[styles.title, { color: colors.text }]}>{item.title}</Text>
            {!!item.description && (
              <Text style={{ color: colors.textMuted, fontSize: 12, marginTop: 4 }}>{item.description}</Text>
            )}
            {!!item.progress_notes && (
              <Text style={{ color: colors.text, fontSize: 12, marginTop: 6 }}>
                Notes: {item.progress_notes}
              </Text>
            )}

            <View style={styles.btnRow}>
              {!isManager && item.status !== 'Submitted for Review' && item.status !== 'Completed' && (
                <>
                  <View style={{ flex: 1 }}>
                    <PrimaryButton
                      title="In Progress"
                      variant="outline"
                      onPress={() =>
                        updateMutation.mutate({
                          id: item.id,
                          status: 'In Progress',
                          notes: 'Developer started refactoring',
                        })
                      }
                    />
                  </View>
                  <View style={{ flex: 1 }}>
                    <PrimaryButton
                      title="Submit Review"
                      onPress={() =>
                        updateMutation.mutate({
                          id: item.id,
                          status: 'Submitted for Review',
                          notes: 'Refactoring submitted for manager review',
                        })
                      }
                    />
                  </View>
                </>
              )}
              {isManager && item.status === 'Submitted for Review' && (
                <View style={{ flex: 1 }}>
                  <PrimaryButton
                    title="Mark Completed"
                    onPress={() =>
                      updateMutation.mutate({
                        id: item.id,
                        status: 'Completed',
                        notes: 'Verified and completed by manager',
                      })
                    }
                  />
                </View>
              )}
            </View>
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
  btnRow: { flexDirection: 'row', gap: 10, marginTop: 12 },
});
