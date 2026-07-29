import { useQuery } from '@tanstack/react-query'
import apiClient from './client'

export interface DatasetSummary {
  dataset_id: string
  dataset_profile_id: string
  display_name: string
  provider: string
  prepared_at_utc: string
  normalized_sha256: string
  instruments: string[]
  coverage_start: string
  coverage_end: string
  frequency: string
  adjustment_policy: string
  row_count: number
  warnings: Array<{
    code: string
    message: string
  }>
}

export interface DatasetListResponse {
  datasets: DatasetSummary[]
}

export interface InstrumentBar {
  session_date: string
  open: number
  high: number
  low: number
  close: number
  volume: number
}

export interface InstrumentBarsResponse {
  dataset_id: string
  dataset_display_name: string
  instrument_id: string
  bars: InstrumentBar[]
}

const listDatasets = async (): Promise<DatasetListResponse> => {
  const response = await apiClient.get<DatasetListResponse>('/data/datasets')
  return response.data
}

const getInstrumentBars = async (
  datasetId: string,
  instrumentId: string,
  limit: number
): Promise<InstrumentBarsResponse> => {
  const response = await apiClient.get<InstrumentBarsResponse>(
    `/data/datasets/${encodeURIComponent(datasetId)}/instruments/${encodeURIComponent(instrumentId)}`,
    { params: { limit } }
  )
  return response.data
}

export const useDatasets = () => {
  return useQuery({
    queryKey: ['data', 'datasets'],
    queryFn: listDatasets,
  })
}

export const useInstrumentBars = (datasetId: string | null, instrumentId: string | null, limit: number) => {
  return useQuery({
    queryKey: ['data', 'datasets', datasetId, 'instruments', instrumentId, limit],
    queryFn: () => getInstrumentBars(datasetId!, instrumentId!, limit),
    enabled: Boolean(datasetId && instrumentId),
  })
}
