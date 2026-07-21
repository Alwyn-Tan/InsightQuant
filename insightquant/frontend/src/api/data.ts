import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import apiClient from './client'

// Data types
export interface UniverseResponse {
  universe: string
  constituents: string[]
}

export interface LoadDataResponse {
  status: string
  records: number
  tickers: string[]
  start: string
  end: string
}

// Data API functions
const getUniverse = async (name: string): Promise<UniverseResponse> => {
  const response = await apiClient.get<UniverseResponse>(`/data/universe/${name}`)
  return response.data
}

const loadData = async (params: {
  tickers: string[]
  start: string
  end: string
}): Promise<LoadDataResponse> => {
  const response = await apiClient.post<LoadDataResponse>('/data/load', params)
  return response.data
}

// React Query hooks
export const useUniverse = (name: string) => {
  return useQuery({
    queryKey: ['data', 'universe', name],
    queryFn: () => getUniverse(name),
    enabled: !!name,
  })
}

export const useLoadData = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (params: { tickers: string[]; start: string; end: string }) =>
      loadData(params),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['data'] })
    },
  })
}
