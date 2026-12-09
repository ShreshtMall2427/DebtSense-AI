import React, { useState } from 'react';
import { Alert, FlatList, StyleSheet, Text, TextInput, View } from 'react-native';
import * as DocumentPicker from 'expo-document-picker';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../services/api';
import { Card, PrimaryButton, StatusBadge, useThemeColors } from '../components/UI';
import { Project, SubmissionItem } from '../types/api';
import { spacing } from '../theme/theme';

export function UploadsCenterScreen() {
  const colors = useThemeColors();
  const queryClient = useQueryClient();
  const [selectedProjectId, setSelectedProjectId] = useState<string>('');
  const [category, setCategory] = useState('refactoring_proposal');
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [pickedFile, setPickedFile] = useState<{ uri: string; name: string; mimeType: string } | null>(null);

  const { data: projects = [] } = useQuery({
    queryKey: ['projects'],
    queryFn: async () => (await api.get<Project[]>('/projects')).data,
  });

  const { data: submissions = [], refetch, isFetching } = useQuery({
    queryKey: ['submissions'],
    queryFn: async () => (await api.get<SubmissionItem[]>('/submissions')).data,
  });

  const activeProjectId = selectedProjectId || projects[0]?.id || '';

  const pickFile = async () => {
    const res = await DocumentPicker.getDocumentAsync({ copyToCacheDirectory: true });
    if (!res.canceled && res.assets[0]) {
      const asset = res.assets[0];
      setPickedFile({
        uri: asset.uri,
        name: asset.name,
        mimeType: asset.mimeType || 'application/octet-stream',
      });
    }
  };

  const uploadMutation = useMutation({
    mutationFn: async () => {
      if (!activeProjectId || !title.trim()) {
        throw new Error('Select a project and enter a submission title');
      }
      const form = new FormData();
      form.append('category', category);
      form.append('title', title.trim());
      form.append('description', description.trim());
      if (pickedFile) {
        form.append('file', {
          uri: pickedFile.uri,
          name: pickedFile.name,
          type: pickedFile.mimeType,
        } as any);
      }
      return (
        await api.post(`/projects/${activeProjectId}/submissions`, form, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })
      ).data;
    },
    onSuccess: (sub: SubmissionItem) => {
      queryClient.invalidateQueries({ queryKey: ['submissions'] });
      setTitle('');
      setDescription('');
      setPickedFile(null);
      Alert.alert('Submitted', `Created versioned submission v${sub.version_number} without overwriting existing files.`);
    },
    onError: (e: any) => Alert.alert('Upload Failed', e?.response?.data?.detail || e.message),
  });

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <FlatList
        data={submissions}
        keyExtractor={(item) => item.id}
        refreshing={isFetching}
        onRefresh={refetch}
        ListHeaderComponent={
          <Card>
            <Text style={[styles.sectionTitle, { color: colors.text }]}>
              Versioned Upload & Submission Center
            </Text>
            <Text style={{ color: colors.textMuted, fontSize: 12, marginBottom: 10 }}>
              Every upload creates a new versioned record. Existing project files are never overwritten.
            </Text>
            <View style={styles.catRow}>
              {['refactoring_proposal', 'technical_doc', 'code_file', 'evidence'].map((c) => (
                <Text
                  key={c}
                  onPress={() => setCategory(c)}
                  style={[
                    styles.catPill,
                    {
                      borderColor: category === c ? colors.secondary : colors.border,
                      color: category === c ? colors.secondary : colors.textMuted,
                    },
                  ]}
                >
                  {c.replace('_', ' ')}
                </Text>
              ))}
            </View>
            <TextInput
              style={[styles.input, { color: colors.text, borderColor: colors.border }]}
              placeholder="Submission Title"
              placeholderTextColor={colors.textMuted}
              value={title}
              onChangeText={setTitle}
            />
            <TextInput
              style={[styles.input, { color: colors.text, borderColor: colors.border }]}
              placeholder="Description / Engineering Notes"
              placeholderTextColor={colors.textMuted}
              value={description}
              onChangeText={setDescription}
            />
            <View style={{ flexDirection: 'row', gap: 10, marginTop: 4 }}>
              <View style={{ flex: 1 }}>
                <PrimaryButton
                  title={pickedFile ? `File: ${pickedFile.name}` : 'Attach File'}
                  variant="outline"
                  onPress={pickFile}
                />
              </View>
              <View style={{ flex: 1 }}>
                <PrimaryButton
                  title={uploadMutation.isPending ? 'Uploading...' : 'Submit Version'}
                  onPress={() => uploadMutation.mutate()}
                  disabled={uploadMutation.isPending}
                />
              </View>
            </View>
          </Card>
        }
        renderItem={({ item }) => (
          <Card>
            <View style={styles.rowBetween}>
              <Text style={{ color: colors.text, fontWeight: '700', flex: 1 }}>
                {item.title} (v{item.version_number})
              </Text>
              <StatusBadge label={item.review_status} tone="info" />
            </View>
            <Text style={{ color: colors.textMuted, fontSize: 12, marginTop: 4 }}>
              Category: {item.category} • {new Date(item.created_at).toLocaleString()}
            </Text>
            {!!item.manager_comments && (
              <Text style={{ color: colors.secondary, fontSize: 12, marginTop: 6 }}>
                Manager Feedback: {item.manager_comments}
              </Text>
            )}
          </Card>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: spacing.lg },
  sectionTitle: { fontSize: 15, fontWeight: '700', marginBottom: 4 },
  catRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginBottom: 10 },
  catPill: { borderWidth: 1, borderRadius: 6, paddingHorizontal: 8, paddingVertical: 4, fontSize: 11, fontWeight: '600' },
  input: { borderWidth: 1, borderRadius: 8, padding: 10, marginBottom: 8, fontSize: 14 },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
});
