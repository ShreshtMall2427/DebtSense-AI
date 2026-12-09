import React, { useState } from 'react';
import { Alert, ScrollView, StyleSheet, Switch, Text, TextInput, View } from 'react-native';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../services/api';
import { useAuthStore } from '../store/useAuthStore';
import { Card, PrimaryButton, StatusBadge, useThemeColors } from '../components/UI';
import { Repository } from '../types/api';
import { spacing } from '../theme/theme';

export function RepositoryIntegrationScreen({ route }: any) {
  const { projectId, projectName } = route.params;
  const colors = useThemeColors();
  const user = useAuthStore((s) => s.user);
  const isManager = user?.role_name === 'manager';
  const queryClient = useQueryClient();

  const [provider, setProvider] = useState<'github' | 'gitlab' | 'bitbucket'>('github');
  const [repoUrl, setRepoUrl] = useState('');
  const [branch, setBranch] = useState('main');
  const [isPrivate, setIsPrivate] = useState(false);
  const [token, setToken] = useState('');

  const { data: repos = [] } = useQuery({
    queryKey: ['repos', projectId],
    queryFn: async () => (await api.get<Repository[]>(`/projects/${projectId}/repositories`)).data,
  });

  const connectMutation = useMutation({
    mutationFn: async () =>
      (
        await api.post(`/projects/${projectId}/repositories`, {
          provider,
          repo_url: repoUrl,
          default_branch: branch,
          is_private: isPrivate,
          access_token: isPrivate && token ? token : undefined,
        })
      ).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['repos', projectId] });
      setRepoUrl('');
      setToken('');
      Alert.alert('Repository Connected', 'Credentials are encrypted server-side and never exposed.');
    },
    onError: (e: any) => Alert.alert('Error', e?.response?.data?.detail || 'Failed to connect repository'),
  });

  const analyzeMutation = useMutation({
    mutationFn: async () =>
      (await api.post(`/projects/${projectId}/analyze`, { branch })).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['analyses', projectId] });
      Alert.alert('Analysis Complete', '6-phase Python AI pipeline finished.');
    },
    onError: (e: any) => Alert.alert('Pipeline Error', e?.response?.data?.detail || 'Analysis failed'),
  });

  return (
    <ScrollView style={[styles.container, { backgroundColor: colors.background }]}>
      <Text style={[styles.header, { color: colors.text }]}>{projectName} • Repositories</Text>

      <Card>
        <Text style={[styles.sectionTitle, { color: colors.text }]}>Connect Git Repository</Text>
        <View style={styles.providerRow}>
          {(['github', 'gitlab', 'bitbucket'] as const).map((p) => (
            <Text
              key={p}
              onPress={() => setProvider(p)}
              style={[
                styles.providerPill,
                {
                  borderColor: provider === p ? colors.secondary : colors.border,
                  color: provider === p ? colors.secondary : colors.textMuted,
                },
              ]}
            >
              {p.toUpperCase()}
            </Text>
          ))}
        </View>
        <TextInput
          style={[styles.input, { color: colors.text, borderColor: colors.border }]}
          placeholder="https://github.com/org/repository"
          placeholderTextColor={colors.textMuted}
          autoCapitalize="none"
          value={repoUrl}
          onChangeText={setRepoUrl}
        />
        <TextInput
          style={[styles.input, { color: colors.text, borderColor: colors.border }]}
          placeholder="Branch (default: main)"
          placeholderTextColor={colors.textMuted}
          value={branch}
          onChangeText={setBranch}
        />
        <View style={styles.rowBetween}>
          <Text style={{ color: colors.text }}>Private Repository (Encrypted Token)</Text>
          <Switch value={isPrivate} onValueChange={setIsPrivate} />
        </View>
        {isPrivate && (
          <TextInput
            style={[styles.input, { color: colors.text, borderColor: colors.border, marginTop: 10 }]}
            placeholder="Personal Access Token / OAuth Token"
            placeholderTextColor={colors.textMuted}
            secureTextEntry
            value={token}
            onChangeText={setToken}
          />
        )}
        <View style={{ marginTop: 12 }}>
          <PrimaryButton title="Connect Repository" onPress={() => connectMutation.mutate()} />
        </View>
      </Card>

      {isManager && (
        <Card>
          <Text style={[styles.sectionTitle, { color: colors.text }]}>Run Python AI Pipeline</Text>
          <Text style={{ color: colors.textMuted, fontSize: 12, marginBottom: 10 }}>
            Executes Phases 1–6 (Radon, AST Clones, GitPython, ChromaDB RAG, 3 AI Agents, CI Gate).
          </Text>
          <PrimaryButton
            title={analyzeMutation.isPending ? 'Running 6-Phase Pipeline...' : 'Trigger Full Analysis'}
            onPress={() => analyzeMutation.mutate()}
            disabled={analyzeMutation.isPending}
          />
        </Card>
      )}

      {repos.map((r) => (
        <Card key={r.id}>
          <View style={styles.rowBetween}>
            <Text style={{ color: colors.text, fontWeight: '700' }}>{r.provider.toUpperCase()}</Text>
            <StatusBadge label={r.is_private ? 'Private (Encrypted)' : 'Public'} tone="info" />
          </View>
          <Text style={{ color: colors.textMuted, fontSize: 12, marginTop: 4 }}>{r.repo_url}</Text>
          <Text style={{ color: colors.textMuted, fontSize: 12, marginTop: 2 }}>
            Branch: {r.default_branch} • Last Commit: {r.last_analyzed_commit || 'Pending'}
          </Text>
        </Card>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: spacing.lg },
  header: { fontSize: 18, fontWeight: '700', marginBottom: spacing.md },
  sectionTitle: { fontSize: 15, fontWeight: '700', marginBottom: 10 },
  providerRow: { flexDirection: 'row', gap: 8, marginBottom: 10 },
  providerPill: { borderWidth: 1, borderRadius: 6, paddingHorizontal: 10, paddingVertical: 5, fontSize: 12, fontWeight: '700' },
  input: { borderWidth: 1, borderRadius: 8, padding: 10, marginBottom: 10, fontSize: 14 },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
});
