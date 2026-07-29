import { useQuery } from '@tanstack/react-query'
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

const listFactors = async (): Promise<FactorListResponse> => {
  const response = await apiClient.get<FactorListResponse>('/factors')
  return response.data
}

export const useFactors = () => {
  return useQuery({
    queryKey: ['factors'],
    queryFn: listFactors,
  })
}
