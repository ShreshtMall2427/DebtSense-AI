import React from 'react';
import { FlatList, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../services/api';
import { Card, StatusBadge, useThemeColors } from '../components/UI';
import { NotificationItem } from '../types/api';
import { spacing } from '../theme/theme';

export function NotificationsScreen() {
  const colors = useThemeColors();
  const queryClient = useQueryClient();

  const { data: items = [], refetch, isFetching } = useQuery({
    queryKey: ['notifications'],
    queryFn: async () => (await api.get<NotificationItem[]>('/notifications')).data,
  });

  const markReadMutation = useMutation({
    mutationFn: async (id: string) => (await api.patch(`/notifications/${id}/read`)).data,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  });

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <FlatList
        data={items}
        keyExtractor={(item) => item.id}
        refreshing={isFetching}
        onRefresh={refetch}
        ListEmptyComponent={
          <Card>
            <Text style={{ color: colors.textMuted }}>No notifications yet.</Text>
          </Card>
        }
        renderItem={({ item }) => (
          <TouchableOpacity onPress={() => !item.is_read && markReadMutation.mutate(item.id)}>
            <Card>
              <View style={styles.rowBetween}>
                <Text style={{ color: colors.text, fontWeight: '700', flex: 1 }}>{item.title}</Text>
                <StatusBadge label={item.is_read ? 'Read' : 'New'} tone={item.is_read ? 'neutral' : 'info'} />
              </View>
              <Text style={{ color: colors.textMuted, fontSize: 13, marginTop: 4 }}>{item.message}</Text>
              <Text style={{ color: colors.textMuted, fontSize: 11, marginTop: 6 }}>
                {new Date(item.created_at).toLocaleString()}
              </Text>
            </Card>
          </TouchableOpacity>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: spacing.lg },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
});
