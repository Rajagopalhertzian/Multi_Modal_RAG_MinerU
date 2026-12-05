import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import type { Document, DocumentListResponse } from '../api/types';

export function useDocuments(page = 1, pageSize = 20, status?: string) {
  return useQuery({
    queryKey: ['documents', page, pageSize, status],
    queryFn: () => api.getDocuments(page, pageSize, status),
    placeholderData: (previous) => previous,
  });
}

export function useDocument(id: string) {
  return useQuery({
    queryKey: ['document', id],
    queryFn: () => api.getDocument(id),
    enabled: !!id,
  });
}

export function useDeleteDocument() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => api.deleteDocument(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });
}

export function useUploadDocument() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (file: File) => {
      const { document_id, upload_url } = await api.getUploadUrl(file.name, file.type);
      await api.uploadToPresignedUrl(upload_url, file);
      return document_id;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });
}

export function useUploadWithProgress() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({
      file,
      onProgress,
    }: {
      file: File;
      onProgress?: (progress: number) => void;
    }) => {
      const { document_id, upload_url } = await api.getUploadUrl(file.name, file.type);
      await api.uploadToPresignedUrl(upload_url, file, onProgress);
      return document_id;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });
}

export function useCollections() {
  return useQuery({
    queryKey: ['collections'],
    queryFn: () => api.getCollections(),
  });
}