import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import apiClient from './client'

// Backtest types
export interface BacktestRun {
  id: number
  strategy_id: number
  status: string
  parameters: Record<string, unknown>
  results?: Record<string, unknown>
  started_at: string | null
  completed_at: string | null
}

export interface BacktestMetrics {
  id: number
  metrics: Record<string, unknown>
}

export interface BacktestTaskStatus {
  task_id: string
  status: string
  result: unknown
}

export interface BacktestListResponse {
  backtests: BacktestRun[]
}

// Backtest API functions
const listBacktests = async (): Promise<BacktestListResponse> => {
  const response = await apiClient.get<BacktestListResponse>('/backtests')
  return response.data
}

const getBacktest = async (backtestId: number): Promise<BacktestRun> => {
  const response = await apiClient.get<BacktestRun>(`/backtests/${backtestId}`)
  return response.data
}

const getBacktestMetrics = async (backtestId: number): Promise<BacktestMetrics> => {
  const response = await apiClient.get<BacktestMetrics>(`/backtests/${backtestId}/metrics`)
  return response.data
}

const getBacktestTaskStatus = async (taskId: string): Promise<BacktestTaskStatus> => {
  const response = await apiClient.get<BacktestTaskStatus>(`/backtests/tasks/${taskId}/status`)
  return response.data
}

// React Query hooks
export const useBacktests = () => {
  return useQuery({
    queryKey: ['backtests'],
    queryFn: listBacktests,
  })
}

export const useBacktest = (backtestId: number) => {
  return useQuery({
    queryKey: ['backtests', backtestId],
    queryFn: () => getBacktest(backtestId),
    enabled: backtestId > 0,
  })
}

export const useBacktestMetrics = (backtestId: number) => {
  return useQuery({
    queryKey: ['backtests', backtestId, 'metrics'],
    queryFn: () => getBacktestMetrics(backtestId),
    enabled: backtestId > 0,
  })
}

export const useBacktestTaskStatus = (taskId: string | null) => {
  return useQuery({
    queryKey: ['backtests', 'tasks', taskId],
    queryFn: () => getBacktestTaskStatus(taskId!),
    enabled: !!taskId,
    refetchInterval: (data) => {
      if (data?.status === 'completed' || data?.status === 'failure') {
        return false
      }
      return 5000 // Poll every 5 seconds
    },
  })
}
