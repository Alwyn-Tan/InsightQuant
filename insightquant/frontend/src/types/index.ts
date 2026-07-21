export interface Factor {
  id: number
  name: string
  category: 'cross_sectional' | 'time_series' | 'meta'
  description: string
  parameters: Record<string, unknown>
  createdAt: string
}

export interface Strategy {
  id: number
  name: string
  description: string
  parameters: Record<string, unknown>
  rebalancingFrequency: string
  createdAt: string
}

export interface BacktestRun {
  id: number
  strategyId: number
  status: 'pending' | 'running' | 'completed' | 'failed'
  parameters: Record<string, unknown>
  results?: {
    sharpeRatio: number
    maxDrawdown: number
    cagr: number
    volatility: number
    turnover: number
  }
  startedAt: string
  completedAt?: string
}

export interface AuditRecord {
  id: number
  timestamp: string
  eventType: string
  strategyName: string
  details: Record<string, unknown>
}

export interface ApiResponse<T> {
  data: T
  status: number
  message?: string
}
