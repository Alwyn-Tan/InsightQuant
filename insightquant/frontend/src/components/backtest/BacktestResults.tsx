import React from 'react'
import { Card, Descriptions, Tag, Spin, Alert } from 'antd'
import { useParams } from 'react-router-dom'
import { useBacktest, useBacktestMetrics } from '../../api/backtests'

const BacktestResults: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const backtestId = parseInt(id || '0', 10)

  const { data: backtestData, isLoading: backtestLoading, error: backtestError } = useBacktest(backtestId)
  const { data: metricsData, isLoading: metricsLoading } = useBacktestMetrics(backtestId)

  const backtest = backtestData
  const metrics = metricsData?.metrics || {}

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'green'
      case 'running':
        return 'blue'
      case 'failed':
        return 'red'
      default:
        return 'default'
    }
  }

  return (
    <div>
      <h1>Backtest Results</h1>
      <p>Backtest ID: {id}</p>

      {backtestError && (
        <Alert
          message="Error loading backtest"
          description={backtestError.message}
          type="error"
          style={{ marginBottom: '16px' }}
        />
      )}

      <Spin spinning={backtestLoading || metricsLoading}>
        {backtest && (
          <>
            <Card title="Backtest Info" style={{ marginBottom: '24px' }}>
              <Descriptions bordered column={2}>
                <Descriptions.Item label="ID">{backtest.id}</Descriptions.Item>
                <Descriptions.Item label="Strategy ID">{backtest.strategy_id}</Descriptions.Item>
                <Descriptions.Item label="Status">
                  <Tag color={getStatusColor(backtest.status)}>{backtest.status}</Tag>
                </Descriptions.Item>
                <Descriptions.Item label="Started">
                  {backtest.started_at ? new Date(backtest.started_at).toLocaleString() : 'N/A'}
                </Descriptions.Item>
                <Descriptions.Item label="Completed">
                  {backtest.completed_at ? new Date(backtest.completed_at).toLocaleString() : 'N/A'}
                </Descriptions.Item>
              </Descriptions>
            </Card>

            <Card title="Performance Metrics" style={{ marginBottom: '24px' }}>
              {Object.keys(metrics).length > 0 ? (
                <Descriptions bordered column={3}>
                  {Object.entries(metrics).map(([key, value]) => (
                    <Descriptions.Item key={key} label={key}>
                      {typeof value === 'number' ? value.toFixed(4) : String(value)}
                    </Descriptions.Item>
                  ))}
                </Descriptions>
              ) : (
                <p>No metrics available yet.</p>
              )}
            </Card>

            <Card title="Parameters">
              <pre>{JSON.stringify(backtest.parameters, null, 2)}</pre>
            </Card>
          </>
        )}

        {!backtest && !backtestLoading && (
          <Alert message="Backtest not found" type="warning" />
        )}
      </Spin>
    </div>
  )
}

export default BacktestResults
