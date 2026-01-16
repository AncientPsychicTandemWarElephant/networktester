/**
 * SOW-101: Profile management query hooks.
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../kiosk-backend';
import { queryKeys } from '../queryKeys';
import type { TrafficProfile } from '../../types/profiles';

/**
 * Get all profiles.
 */
export function useProfiles() {
  return useQuery({
    queryKey: queryKeys.profiles,
    queryFn: async () => {
      const { data } = await api.get<TrafficProfile[]>('/profiles');
      return data;
    },
  });
}

/**
 * Get single profile by ID.
 */
export function useProfile(id: string | null) {
  return useQuery({
    queryKey: queryKeys.profile(id ?? ''),
    queryFn: async () => {
      const { data } = await api.get<TrafficProfile>(`/profiles/${id}`);
      return data;
    },
    enabled: !!id,
  });
}

/**
 * Create profile mutation.
 */
export function useCreateProfile() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (profile: Omit<TrafficProfile, 'id'>) => {
      const { data } = await api.post<TrafficProfile>('/profiles', profile);
      return data;
    },
    onSuccess: (newProfile) => {
      queryClient.setQueryData(queryKeys.profile(newProfile.id), newProfile);
      queryClient.invalidateQueries({ queryKey: queryKeys.profiles });
    },
  });
}

/**
 * Update profile mutation with optimistic updates.
 */
export function useUpdateProfile() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ id, updates }: { id: string; updates: Partial<TrafficProfile> }) => {
      const { data } = await api.patch<TrafficProfile>(`/profiles/${id}`, updates);
      return data;
    },
    onMutate: async ({ id, updates }) => {
      // Cancel any outgoing refetches
      await queryClient.cancelQueries({ queryKey: queryKeys.profile(id) });

      // Snapshot previous value
      const previous = queryClient.getQueryData<TrafficProfile>(queryKeys.profile(id));

      // Optimistically update
      if (previous) {
        queryClient.setQueryData(queryKeys.profile(id), {
          ...previous,
          ...updates,
        });
      }

      return { previous };
    },
    onError: (_err, { id }, context) => {
      // Rollback on error
      if (context?.previous) {
        queryClient.setQueryData(queryKeys.profile(id), context.previous);
      }
    },
    onSettled: (_, __, { id }) => {
      // Refetch to ensure server state
      queryClient.invalidateQueries({ queryKey: queryKeys.profile(id) });
      queryClient.invalidateQueries({ queryKey: queryKeys.profiles });
    },
  });
}

/**
 * Delete profile mutation.
 */
export function useDeleteProfile() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (id: string) => {
      await api.delete(`/profiles/${id}`);
      return id;
    },
    onSuccess: (id) => {
      queryClient.removeQueries({ queryKey: queryKeys.profile(id) });
      queryClient.invalidateQueries({ queryKey: queryKeys.profiles });
    },
  });
}
