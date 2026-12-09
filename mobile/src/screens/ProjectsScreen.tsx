import React, { useState } from 'react';
import { Alert, FlatList, Modal, StyleSheet, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigation } from '@react-navigation/native';
import { api } from '../services/api';
import { useAuthStore } from '../store/useAuthStore';
import { Card, PrimaryButton, StatusBadge, useThemeColors } from '../components/UI';
import { Project } from '../types/api';
import { spacing } from '../theme/theme';

export function ProjectsScreen() {
  const colors = useThemeColors();
  const user = useAuthStore((s) => s.user);
  const isManager = user?.role_name === 'manager';
  const navigation = useNavigation<any>();
  const queryClient = useQueryClient();

  const [modalOpen, setModalOpen] = useState(false);
  const [name, setName] = useState('');
  const [repoName, setRepoName] = useState('');
  const [description, setDescription] = useState('');

  const { data: projects = [], refetch, isFetching } = useQuery({
    queryKey: ['projects'],
    queryFn: async () => (await api.get<Project[]>('/projects')).data,
  });

  const createMutation = useMutation({
    mutationFn: async () =>
      (await api.post('/projects', { name, repository_name: repoName, description, programming_language: 'Python' })).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] });
      setModalOpen(false);
      setName('');
      setRepoName('');
      setDescription('');
    },
    onError: (e: any) => Alert.alert('Error', e?.response?.data?.detail || 'Failed to create project'),
  });

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      {isManager && (
        <View style={{ marginBottom: spacing.md }}>
          <PrimaryButton title="+ Create Project" onPress={() => setModalOpen(true)} />
        </View>
      )}

      <FlatList
        data={projects}
        keyExtractor={(item) => item.id}
        refreshing={isFetching}
        onRefresh={refetch}
        renderItem={({ item }) => (
          <Card>
            <View style={styles.rowBetween}>
              <Text style={[styles.title, { color: colors.text }]}>{item.name}</Text>
              <StatusBadge
                label={item.health_indicator}
                tone={item.health_indicator === 'critical' ? 'critical' : item.health_indicator === 'warning' ? 'warning' : 'success'}
              />
            </View>
            <Text style={{ color: colors.textMuted, fontSize: 12, marginTop: 4 }}>
              {item.repository_name} • {item.programming_language} • Score: {item.technical_debt_score}
            </Text>
            {!!item.description && (
              <Text style={{ color: colors.text, fontSize: 13, marginTop: 8 }}>{item.description}</Text>
            )}
            <View style={styles.actionsRow}>
              <TouchableOpacity
                onPress={() => navigation.navigate('TechnicalDebtAnalysis', { projectId: item.id, projectName: item.name })}
                style={[styles.chipBtn, { borderColor: colors.secondary }]}
              >
                <Text style={{ color: colors.secondary, fontSize: 12, fontWeight: '600' }}>Debt Analysis</Text>
              </TouchableOpacity>
              <TouchableOpacity
                onPress={() => navigation.navigate('RepositoryIntegration', { projectId: item.id, projectName: item.name })}
                style={[styles.chipBtn, { borderColor: colors.border }]}
              >
                <Text style={{ color: colors.text, fontSize: 12, fontWeight: '600' }}>Repositories</Text>
              </TouchableOpacity>
              <TouchableOpacity
                onPress={() => navigation.navigate('AiAgents', { projectId: item.id, projectName: item.name })}
                style={[styles.chipBtn, { borderColor: colors.border }]}
              >
                <Text style={{ color: colors.text, fontSize: 12, fontWeight: '600' }}>AI Agents</Text>
              </TouchableOpacity>
            </View>
          </Card>
        )}
      />

      <Modal visible={modalOpen} animationType="slide" transparent>
        <View style={styles.modalOverlay}>
          <Card style={{ width: '90%' }}>
            <Text style={[styles.title, { color: colors.text, marginBottom: 12 }]}>New Enterprise Project</Text>
            <TextInput
              style={[styles.input, { color: colors.text, borderColor: colors.border }]}
              placeholder="Project Name"
              placeholderTextColor={colors.textMuted}
              value={name}
              onChangeText={setName}
            />
            <TextInput
              style={[styles.input, { color: colors.text, borderColor: colors.border }]}
              placeholder="Repository Slug (e.g. billing-core)"
              placeholderTextColor={colors.textMuted}
              value={repoName}
              onChangeText={setRepoName}
            />
            <TextInput
              style={[styles.input, { color: colors.text, borderColor: colors.border }]}
              placeholder="Description"
              placeholderTextColor={colors.textMuted}
              value={description}
              onChangeText={setDescription}
            />
            <View style={{ flexDirection: 'row', gap: 10, marginTop: 12 }}>
              <View style={{ flex: 1 }}>
                <PrimaryButton title="Cancel" variant="outline" onPress={() => setModalOpen(false)} />
              </View>
              <View style={{ flex: 1 }}>
                <PrimaryButton title="Create" onPress={() => createMutation.mutate()} />
              </View>
            </View>
          </Card>
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: spacing.lg },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  title: { fontSize: 16, fontWeight: '700' },
  actionsRow: { flexDirection: 'row', gap: 8, marginTop: 12, flexWrap: 'wrap' },
  chipBtn: { borderWidth: 1, borderRadius: 6, paddingHorizontal: 10, paddingVertical: 6 },
  modalOverlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.5)', justifyContent: 'center', alignItems: 'center' },
  input: { borderWidth: 1, borderRadius: 8, padding: 10, marginBottom: 10, fontSize: 14 },
});
