import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import apiClient from './client'

// Factor types
export interface Factor {
  id: number
  name: string
  category: string
  description: string
  parameters: Record<string, unknown>
  created_at: string
}

export interface FactorListResponse {
  factors: Factor[]
}

export interface AvailableFactorsResponse {
  factors: Record<string, string>
}

// Factor API functions
const listFactors = async (): Promise<FactorListResponse> => {
  const response = await apiClient.get<FactorListResponse>('/factors')
  return response.data
}

const listAvailableFactors = async (): Promise<AvailableFactorsResponse> => {
  const response = await apiClient.get<AvailableFactorsResponse>('/factors/available')
  return response.data
}

const getFactor = async (factorId: number): Promise<Factor> => {
  const response = await apiClient.get<Factor>(`/factors/${factorId}`)
  return response.data
}

const computeFactor = async (factorName: string): Promise<{ factor: string; status: string; name: string; frequency: string }> => {
  const response = await apiClient.post(`/factors/${factorName}/compute`)
  return response.data
}

// React Query hooks
export const useFactors = () => {
  return useQuery({
    queryKey: ['factors'],
    queryFn: listFactors,
  })
}

export const useAvailableFactors = () => {
  return useQuery({
    queryKey: ['factors', 'available'],
    queryFn: listAvailableFactors,
  })
}

export const useFactor = (factorId: number) => {
  return useQuery({
    queryKey: ['factors', factorId],
    queryFn: () => getFactor(factorId),
    enabled: factorId > 0,
  })
}

export const useComputeFactor = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ factorName }: { factorName: string }) => computeFactor(factorName),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['factors'] })
    },
  })
}
