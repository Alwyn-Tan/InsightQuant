import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import apiClient from './client'

// Backtest types
export interface BacktestRun {
  id: number
  strategy_id: number
  dataset_id: string
  status: string
  parameters: Record<string, unknown>
  results?: Record<string, unknown>
  error_message?: string | null
  error_details?: Record<string, unknown> | null
  config_checksum?: string | null
  provenance?: Record<string, unknown> | null
  celery_task_id?: string | null
  started_at: string | null
  completed_at: string | null
}

export interface BacktestCreate {
  strategy_id: number
  dataset_id: string
  parameters: Record<string, unknown>
}

export interface BacktestArtifactSummary {
  id: number
  artifacts: Record<string, { count: number }>
}

export interface BacktestArtifact {
  id: number
  artifact: string
  data: unknown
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

const createBacktest = async (backtest: BacktestCreate): Promise<BacktestRun> => {
  const response = await apiClient.post<BacktestRun>('/backtests', backtest)
  return response.data
}

const getBacktestArtifactSummary = async (backtestId: number): Promise<BacktestArtifactSummary> => {
  const response = await apiClient.get<BacktestArtifactSummary>(`/backtests/${backtestId}/artifacts`)
  return response.data
}

const getBacktestArtifact = async (
  backtestId: number,
  artifact: string
): Promise<BacktestArtifact> => {
  const response = await apiClient.get<BacktestArtifact>(
    `/backtests/${backtestId}/artifacts/${artifact}`
  )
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
    refetchInterval: (query) => {
      const status = query.state.data?.status
      return status === 'pending' || status === 'queued' || status === 'running' ? 2000 : false
    },
  })
}

export const useCreateBacktest = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: createBacktest,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['backtests'] })
    },
  })
}

export const useBacktestArtifactSummary = (backtestId: number, enabled: boolean) => {
  return useQuery({
    queryKey: ['backtests', backtestId, 'artifacts'],
    queryFn: () => getBacktestArtifactSummary(backtestId),
    enabled: backtestId > 0 && enabled,
  })
}

export const useBacktestArtifact = (backtestId: number, artifact: string, enabled: boolean) => {
  return useQuery({
    queryKey: ['backtests', backtestId, 'artifacts', artifact],
    queryFn: () => getBacktestArtifact(backtestId, artifact),
    enabled: backtestId > 0 && enabled,
  })
}
