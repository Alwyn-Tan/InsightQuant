import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import apiClient from './client'

// Compliance types
export interface AuditRecord {
  id: number
  timestamp: string
  event_type: string
  strategy_id: number | null
  details: Record<string, unknown>
  user_id: string | null
}

export interface ComplianceReport {
  period: string
  total_trades: number
  total_turnover: number
  compliance_violations: number
}

export interface AuditLogResponse {
  records: AuditRecord[]
}

// Compliance API functions
const getAuditLog = async (params?: {
  event_type?: string
  strategy_id?: number
  user_id?: string
  limit?: number
}): Promise<AuditLogResponse> => {
  const response = await apiClient.get<AuditLogResponse>('/compliance/audit-log', {
    params,
  })
  return response.data
}

const createAuditLog = async (params: {
  event_type: string
  strategy_id?: number
  details?: Record<string, unknown>
  user_id?: string
}): Promise<AuditRecord> => {
  const response = await apiClient.post<AuditRecord>('/compliance/audit-log', params)
  return response.data
}

const getComplianceReport = async (period: string): Promise<ComplianceReport> => {
  const response = await apiClient.get<ComplianceReport>('/compliance/reports', {
    params: { period },
  })
  return response.data
}

// React Query hooks
export const useAuditLog = (params?: {
  event_type?: string
  strategy_id?: number
  user_id?: string
  limit?: number
}) => {
  return useQuery({
    queryKey: ['compliance', 'audit-log', params],
    queryFn: () => getAuditLog(params),
  })
}

export const useCreateAuditLog = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (params: {
      event_type: string
      strategy_id?: number
      details?: Record<string, unknown>
      user_id?: string
    }) => createAuditLog(params),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['compliance'] })
    },
  })
}

export const useComplianceReport = (period: string) => {
  return useQuery({
    queryKey: ['compliance', 'reports', period],
    queryFn: () => getComplianceReport(period),
    enabled: !!period,
  })
}
