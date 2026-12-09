import React from 'react';
import { RefreshControl, ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { useQuery } from '@tanstack/react-query';
import { useNavigation } from '@react-navigation/native';
import { api } from '../services/api';
import { useAuthStore } from '../store/useAuthStore';
import { Card, MetricTile, StatusBadge, useThemeColors } from '../components/UI';
import { NotificationItem, OrgAnalytics, Project, SubmissionItem, TaskItem } from '../types/api';
import { spacing } from '../theme/theme';

export function DashboardScreen() {
  const colors = useThemeColors();
  const user = useAuthStore((s) => s.user);
  const navigation = useNavigation<any>();
  const isManager = user?.role_name === 'manager';

  const orgQuery = useQuery({
    queryKey: ['org-analytics'],
    queryFn: async () => (await api.get<OrgAnalytics>('/analytics/organization')).data,
    enabled: isManager,
  });

  const projectsQuery = useQuery({
    queryKey: ['projects'],
    queryFn: async () => (await api.get<Project[]>('/projects')).data,
  });

  const tasksQuery = useQuery({
    queryKey: ['tasks'],
    queryFn: async () => (await api.get<TaskItem[]>('/tasks')).data,
  });

  const submissionsQuery = useQuery({
    queryKey: ['submissions'],
    queryFn: async () => (await api.get<SubmissionItem[]>('/submissions')).data,
    enabled: !isManager,
  });

  const notificationsQuery = useQuery({
    queryKey: ['notifications'],
    queryFn: async () => (await api.get<NotificationItem[]>('/notifications')).data,
  });

  const refreshing = projectsQuery.isFetching || tasksQuery.isFetching || orgQuery.isFetching;
  const onRefresh = () => {
    projectsQuery.refetch();
    tasksQuery.refetch();
    notificationsQuery.refetch();
    if (isManager) orgQuery.refetch();
    else submissionsQuery.refetch();
  };

  const unreadCount = (notificationsQuery.data || []).filter((n) => !n.is_read).length;

  return (
    <ScrollView
      style={[styles.container, { backgroundColor: colors.background }]}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
    >
      <View style={styles.headerRow}>
        <View>
          <Text style={[styles.greeting, { color: colors.text }]}>
            {isManager ? 'Executive Engineering Overview' : 'Developer Workspace'}
          </Text>
          <Text style={[styles.sub, { color: colors.textMuted }]}>
            {user?.full_name} • {user?.role_name.replace('_', ' ').toUpperCase()}
          </Text>
        </View>
        <TouchableOpacity onPress={() => navigation.navigate('Notifications')}>
          <StatusBadge label={`${unreadCount} Alerts`} tone={unreadCount > 0 ? 'warning' : 'neutral'} />
        </TouchableOpacity>
      </View>

      {isManager && orgQuery.data ? (
        <View style={styles.grid}>
          <MetricTile label="Total Projects" value={orgQuery.data.total_projects} />
          <MetricTile label="Active Projects" value={orgQuery.data.active_projects} accent={colors.secondary} />
          <MetricTile label="High Priority Debt" value={orgQuery.data.high_priority_debt} accent={colors.critical} />
          <MetricTile label="Pending Approvals" value={orgQuery.data.pending_approvals} accent={colors.warning} />
          <MetricTile label="Active Tasks" value={orgQuery.data.active_tasks} />
          <MetricTile label="Completed Tasks" value={orgQuery.data.completed_tasks} accent={colors.success} />
        </View>
      ) : (
        <View style={styles.grid}>
          <MetricTile label="Assigned Projects" value={(projectsQuery.data || []).length} accent={colors.secondary} />
          <MetricTile label="Assigned Tasks" value={(tasksQuery.data || []).length} />
          <MetricTile label="My Submissions" value={(submissionsQuery.data || []).length} accent={colors.success} />
          <MetricTile label="Unread Alerts" value={unreadCount} accent={colors.warning} />
        </View>
      )}

      <Card style={{ marginTop: spacing.md }}>
        <Text style={[styles.sectionTitle, { color: colors.text }]}>Assigned & Active Projects</Text>
        {(projectsQuery.data || []).slice(0, 4).map((p) => (
          <TouchableOpacity
            key={p.id}
            style={[styles.listRow, { borderBottomColor: colors.border }]}
            onPress={() => navigation.navigate('TechnicalDebtAnalysis', { projectId: p.id, projectName: p.name })}
          >
            <View style={{ flex: 1 }}>
              <Text style={[styles.rowTitle, { color: colors.text }]}>{p.name}</Text>
              <Text style={{ color: colors.textMuted, fontSize: 12 }}>
                {p.repository_name} • Debt Score: {p.technical_debt_score}
              </Text>
            </View>
            <StatusBadge
              label={p.health_indicator}
              tone={p.health_indicator === 'critical' ? 'critical' : p.health_indicator === 'warning' ? 'warning' : 'success'}
            />
          </TouchableOpacity>
        ))}
        {(projectsQuery.data || []).length === 0 && (
          <Text style={{ color: colors.textMuted, fontSize: 13 }}>No projects assigned yet.</Text>
        )}
      </Card>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: spacing.lg },
  headerRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: spacing.lg },
  greeting: { fontSize: 19, fontWeight: '700' },
  sub: { fontSize: 12, marginTop: 2 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', marginHorizontal: -4 },
  sectionTitle: { fontSize: 15, fontWeight: '700', marginBottom: spacing.sm },
  listRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: 10, borderBottomWidth: 1 },
  rowTitle: { fontSize: 14, fontWeight: '600' },
});
