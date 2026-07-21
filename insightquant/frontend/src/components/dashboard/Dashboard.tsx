import React from 'react'
import { Card, Row, Col, Statistic, Spin, Alert } from 'antd'
import { ArrowUpOutlined, ArrowDownOutlined } from '@ant-design/icons'
import { useBacktests } from '../../api/backtests'
import { useStrategies } from '../../api/strategies'

const Dashboard: React.FC = () => {
  const { data: backtestsData, isLoading: backtestsLoading } = useBacktests()
  const { data: strategiesData, isLoading: strategiesLoading } = useStrategies()

  const backtests = backtestsData?.backtests || []
  const strategies = strategiesData?.strategies || []

  // Calculate statistics from real data
  const totalBacktests = backtests.length
  const activeStrategies = strategies.length
  const completedBacktests = backtests.filter((b) => b.status === 'completed').length
  const failedBacktests = backtests.filter((b) => b.status === 'failed').length

  // Find best Sharpe ratio from completed backtests
  let bestSharpe = 0
  let maxDrawdown = 0

  backtests.forEach((backtest) => {
    if (backtest.results) {
      const sharpe = (backtest.results.sharpe_ratio as number) || 0
      const dd = (backtest.results.max_drawdown as number) || 0
      if (sharpe > bestSharpe) bestSharpe = sharpe
      if (dd < maxDrawdown) maxDrawdown = dd
    }
  })

  return (
    <div>
      <h1>Dashboard</h1>

      <Spin spinning={backtestsLoading || strategiesLoading}>
        <Row gutter={[16, 16]}>
          <Col xs={24} sm={12} lg={6}>
            <Card>
              <Statistic
                title="Total Backtests"
                value={totalBacktests}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </Col>
          <Col xs={24} sm={12} lg={6}>
            <Card>
              <Statistic
                title="Active Strategies"
                value={activeStrategies}
                valueStyle={{ color: '#52c41a' }}
              />
            </Card>
          </Col>
          <Col xs={24} sm={12} lg={6}>
            <Card>
              <Statistic
                title="Completed Backtests"
                value={completedBacktests}
                valueStyle={{ color: '#52c41a' }}
              />
            </Card>
          </Col>
          <Col xs={24} sm={12} lg={6}>
            <Card>
              <Statistic
                title="Failed Backtests"
                value={failedBacktests}
                valueStyle={{ color: failedBacktests > 0 ? '#cf1322' : '#52c41a' }}
              />
            </Card>
          </Col>
        </Row>

        {bestSharpe > 0 && (
          <Row gutter={[16, 16]} style={{ marginTop: '16px' }}>
            <Col xs={24} sm={12} lg={6}>
              <Card>
                <Statistic
                  title="Best Sharpe Ratio"
                  value={bestSharpe}
                  precision={2}
                  valueStyle={{ color: '#52c41a' }}
                  prefix={<ArrowUpOutlined />}
                />
              </Card>
            </Col>
            <Col xs={24} sm={12} lg={6}>
              <Card>
                <Statistic
                  title="Max Drawdown"
                  value={maxDrawdown * 100}
                  precision={1}
                  suffix="%"
                  valueStyle={{ color: '#cf1322' }}
                  prefix={<ArrowDownOutlined />}
                />
              </Card>
            </Col>
          </Row>
        )}

        <Row gutter={[16, 16]} style={{ marginTop: '24px' }}>
          <Col xs={24} lg={12}>
            <Card title="Recent Backtests">
              {backtests.length > 0 ? (
                <div>
                  {backtests.slice(0, 5).map((backtest) => (
                    <div key={backtest.id} style={{ marginBottom: '8px', padding: '8px', borderBottom: '1px solid #f0f0f0' }}>
                      <strong>Backtest #{backtest.id}</strong>
                      <span style={{ marginLeft: '8px', color: '#888' }}>
                        Strategy: {backtest.strategy_id}
                      </span>
                      <span
                        style={{
                          marginLeft: '8px',
                          padding: '2px 8px',
                          borderRadius: '4px',
                          fontSize: '12px',
                          backgroundColor:
                            backtest.status === 'completed'
                              ? '#f6ffed'
                              : backtest.status === 'failed'
                              ? '#fff2f0'
                              : '#e6f7ff',
                          color:
                            backtest.status === 'completed'
                              ? '#52c41a'
                              : backtest.status === 'failed'
                              ? '#cf1322'
                              : '#1890ff',
                        }}
                      >
                        {backtest.status}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <Alert message="No backtests yet. Create one from the Strategy Builder." type="info" />
              )}
            </Card>
          </Col>
          <Col xs={24} lg={12}>
            <Card title="Active Strategies">
              {strategies.length > 0 ? (
                <div>
                  {strategies.map((strategy) => (
                    <div key={strategy.id} style={{ marginBottom: '8px', padding: '8px', borderBottom: '1px solid #f0f0f0' }}>
                      <strong>{strategy.name}</strong>
                      <span style={{ marginLeft: '8px', color: '#888' }}>
                        {strategy.rebalancing_frequency}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <Alert message="No strategies configured yet." type="info" />
              )}
            </Card>
          </Col>
        </Row>
      </Spin>
    </div>
  )
}

export default Dashboard
