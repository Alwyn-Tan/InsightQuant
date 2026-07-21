import React, { useState } from 'react'
import { Card, Table, Tag, Spin, Alert, DatePicker, Button, Space } from 'antd'
import type { ColumnsType } from 'antd/es/table'
import { useAuditLog, useComplianceReport } from '../../api/compliance'

const ComplianceCenter: React.FC = () => {
  const [period, setPeriod] = useState('2024-01')

  const { data: auditData, isLoading: auditLoading, error: auditError } = useAuditLog({ limit: 100 })
  const { data: reportData, isLoading: reportLoading } = useComplianceReport(period)

  const columns: ColumnsType<Record<string, unknown>> = [
    {
      title: 'Timestamp',
      dataIndex: 'timestamp',
      key: 'timestamp',
      render: (timestamp: string) => new Date(timestamp).toLocaleString(),
    },
    {
      title: 'Event Type',
      dataIndex: 'event_type',
      key: 'event_type',
      render: (eventType: string) => (
        <Tag color={eventType.includes('violation') ? 'red' : 'blue'}>
          {eventType}
        </Tag>
      ),
    },
    {
      title: 'Strategy ID',
      dataIndex: 'strategy_id',
      key: 'strategy_id',
      render: (id: number | null) => id || 'N/A',
    },
    {
      title: 'User',
      dataIndex: 'user_id',
      key: 'user_id',
      render: (userId: string | null) => userId || 'N/A',
    },
    {
      title: 'Details',
      dataIndex: 'details',
      key: 'details',
      render: (details: Record<string, unknown>) => (
        <pre style={{ margin: 0, fontSize: '12px' }}>
          {JSON.stringify(details, null, 2)}
        </pre>
      ),
    },
  ]

  const records = auditData?.records || []

  return (
    <div>
      <h1>Compliance Center</h1>

      {auditError && (
        <Alert
          message="Error loading audit log"
          description={auditError.message}
          type="error"
          style={{ marginBottom: '16px' }}
        />
      )}

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="Compliance Report">
            <Spin spinning={reportLoading}>
              {reportData && (
                <Descriptions bordered column={2}>
                  <Descriptions.Item label="Period">{reportData.period}</Descriptions.Item>
                  <Descriptions.Item label="Total Trades">{reportData.total_trades}</Descriptions.Item>
                  <Descriptions.Item label="Total Turnover">
                    ${reportData.total_turnover.toFixed(2)}
                  </Descriptions.Item>
                  <Descriptions.Item label="Violations">
                    <Tag color={reportData.compliance_violations > 0 ? 'red' : 'green'}>
                      {reportData.compliance_violations}
                    </Tag>
                  </Descriptions.Item>
                </Descriptions>
              )}
            </Spin>

            <Space style={{ marginTop: '16px' }}>
              <DatePicker.MonthPicker
                placeholder="Select period"
                onChange={(date) => {
                  if (date) {
                    setPeriod(date.format('YYYY-MM'))
                  }
                }}
              />
              <Button onClick={() => setPeriod('2024-01')}>Reset</Button>
            </Space>
          </Card>
        </Col>
      </Row>

      <Card title="Audit Log" style={{ marginTop: '16px' }}>
        <Spin spinning={auditLoading}>
          <Table
            columns={columns}
            dataSource={records.map((r) => ({ ...r, key: r.id }))}
            rowKey="id"
            pagination={{ pageSize: 10 }}
          />
        </Spin>
      </Card>
    </div>
  )
}

export default ComplianceCenter
