import React, { useState } from 'react'
import { Card, Form, Input, Select, Button, Row, Col, Spin, Alert, Tag } from 'antd'
import { useStrategies, useAvailableStrategies, useQueueBacktest } from '../../api/strategies'

const { Option } = Select

const StrategyBuilder: React.FC = () => {
  const [form] = Form.useForm()
  const [queuedTaskId, setQueuedTaskId] = useState<string | null>(null)

  const { data: strategiesData, isLoading: strategiesLoading } = useStrategies()
  const { data: availableData, isLoading: availableLoading } = useAvailableStrategies()
  const queueBacktest = useQueueBacktest()

  const onFinish = (values: Record<string, unknown>) => {
    const strategyName = values.name as string
    queueBacktest.mutate(
      { strategyName },
      {
        onSuccess: (data) => {
          setQueuedTaskId(data.task_id)
        },
      }
    )
  }

  const availableStrategies = availableData?.strategies || {}
  const dbStrategies = strategiesData?.strategies || []

  return (
    <div>
      <h1>Strategy Builder</h1>

      {queueBacktest.isSuccess && (
        <Alert
          message="Backtest Queued"
          description={`Task ID: ${queuedTaskId}. The backtest is running in the background.`}
          type="success"
          showIcon
          closable
          style={{ marginBottom: '16px' }}
        />
      )}

      {queueBacktest.isError && (
        <Alert
          message="Failed to queue backtest"
          type="error"
          showIcon
          closable
          style={{ marginBottom: '16px' }}
        />
      )}

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="Configure Strategy">
            <Form form={form} layout="vertical" onFinish={onFinish}>
              <Form.Item
                label="Strategy Name"
                name="name"
                rules={[{ required: true, message: 'Please select a strategy' }]}
              >
                <Select placeholder="Select a strategy" loading={availableLoading}>
                  {Object.entries(availableStrategies).map(([name, description]) => (
                    <Option key={name} value={name}>
                      {name} - {description as string}
                    </Option>
                  ))}
                </Select>
              </Form.Item>

              <Form.Item
                label="Universe"
                name="universe"
                initialValue="SPY"
              >
                <Select placeholder="Select a universe">
                  <Option value="SPY">S&P 500 (SPY)</Option>
                  <Option value="QQQ">Nasdaq 100 (QQQ)</Option>
                  <Option value="DIA">Dow Jones (DIA)</Option>
                  <Option value="IWM">Russell 2000 (IWM)</Option>
                </Select>
              </Form.Item>

              <Form.Item
                label="Rebalancing Frequency"
                name="frequency"
                initialValue="monthly"
              >
                <Select>
                  <Option value="daily">Daily</Option>
                  <Option value="weekly">Weekly</Option>
                  <Option value="monthly">Monthly</Option>
                  <Option value="quarterly">Quarterly</Option>
                </Select>
              </Form.Item>

              <Form.Item
                label="Start Date"
                name="start_date"
                initialValue="2020-01-01"
              >
                <Input type="date" />
              </Form.Item>

              <Form.Item
                label="End Date"
                name="end_date"
                initialValue="2023-12-31"
              >
                <Input type="date" />
              </Form.Item>

              <Form.Item
                label="Initial Capital ($)"
                name="initial_capital"
                initialValue={1000000}
              >
                <Input type="number" />
              </Form.Item>

              <Form.Item>
                <Button
                  type="primary"
                  htmlType="submit"
                  loading={queueBacktest.isPending}
                >
                  Run Backtest
                </Button>
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col xs={24} lg={12}>
          <Card title="Available Strategies">
            <Spin spinning={strategiesLoading}>
              {dbStrategies.length > 0 ? (
                <div>
                  {dbStrategies.map((strategy) => (
                    <Tag key={strategy.id} color="blue" style={{ margin: '4px' }}>
                      {strategy.name} ({strategy.rebalancing_frequency})
                    </Tag>
                  ))}
                </div>
              ) : (
                <p>No strategies in database yet.</p>
              )}
            </Spin>
          </Card>

          <Card title="Strategy Descriptions" style={{ marginTop: '16px' }}>
            {Object.entries(availableStrategies).map(([name, description]) => (
              <div key={name} style={{ marginBottom: '8px' }}>
                <Tag color="green">{name}</Tag>
                <span style={{ marginLeft: '8px' }}>{description as string}</span>
              </div>
            ))}
          </Card>
        </Col>
      </Row>
    </div>
  )
}

export default StrategyBuilder
