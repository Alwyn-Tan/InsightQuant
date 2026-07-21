import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import apiClient from './client'

// Strategy types
export interface Strategy {
  id: number
  name: string
  description: string
  parameters: Record<string, unknown>
  rebalancing_frequency: string
  created_at: string
}

export interface StrategyListResponse {
  strategies: Strategy[]
}

export interface AvailableStrategiesResponse {
  strategies: Record<string, string>
}

export interface BacktestQueueResponse {
  strategy: string
  status: string
  task_id: string
}

// Strategy API functions
const listStrategies = async (): Promise<StrategyListResponse> => {
  const response = await apiClient.get<StrategyListResponse>('/strategies')
  return response.data
}

const listAvailableStrategies = async (): Promise<AvailableStrategiesResponse> => {
  const response = await apiClient.get<AvailableStrategiesResponse>('/strategies/available')
  return response.data
}

const getStrategy = async (strategyId: number): Promise<Strategy> => {
  const response = await apiClient.get<Strategy>(`/strategies/${strategyId}`)
  return response.data
}

const queueBacktest = async (strategyName: string): Promise<BacktestQueueResponse> => {
  const response = await apiClient.post<BacktestQueueResponse>(`/strategies/${strategyName}/backtest`)
  return response.data
}

// React Query hooks
export const useStrategies = () => {
  return useQuery({
    queryKey: ['strategies'],
    queryFn: listStrategies,
  })
}

export const useAvailableStrategies = () => {
  return useQuery({
    queryKey: ['strategies', 'available'],
    queryFn: listAvailableStrategies,
  })
}

export const useStrategy = (strategyId: number) => {
  return useQuery({
    queryKey: ['strategies', strategyId],
    queryFn: () => getStrategy(strategyId),
    enabled: strategyId > 0,
  })
}

export const useQueueBacktest = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ strategyName }: { strategyName: string }) => queueBacktest(strategyName),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['backtests'] })
    },
  })
}
