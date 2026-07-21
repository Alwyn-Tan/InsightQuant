import React, { useState } from 'react'
import { Card, Table, Button, Space, Spin, Alert, Tag } from 'antd'
import type { ColumnsType } from 'antd/es/table'
import { useFactors, useAvailableFactors, useComputeFactor } from '../../api/factors'

const FactorExplorer: React.FC = () => {
  const [selectedFactor, setSelectedFactor] = useState<string | null>(null)

  const { data: factorsData, isLoading: factorsLoading, error: factorsError } = useFactors()
  const { data: availableData, isLoading: availableLoading } = useAvailableFactors()
  const computeFactor = useComputeFactor()

  const columns: ColumnsType<Record<string, unknown>> = [
    { title: 'Name', dataIndex: 'name', key: 'name' },
    { title: 'Category', dataIndex: 'category', key: 'category' },
    { title: 'Description', dataIndex: 'description', key: 'description' },
    {
      title: 'Frequency',
      dataIndex: 'frequency',
      key: 'frequency',
      render: (frequency: string) => (
        <Tag color="blue">{frequency || 'N/A'}</Tag>
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_, record: Record<string, unknown>) => (
        <Space>
          <Button
            type="primary"
            size="small"
            loading={computeFactor.isPending && selectedFactor === record.name as string}
            onClick={() => {
              setSelectedFactor(record.name as string)
              computeFactor.mutate({ factorName: record.name as string })
            }}
          >
            Compute
          </Button>
        </Space>
      ),
    },
  ]

  const factors = factorsData?.factors || []

  return (
    <div>
      <h1>Factor Explorer</h1>

      {factorsError && (
        <Alert
          message="Error loading factors"
          description={factorsError.message}
          type="error"
          style={{ marginBottom: '16px' }}
        />
      )}

      {computeFactor.isSuccess && (
        <Alert
          message={`Factor "${selectedFactor}" computed successfully`}
          type="success"
          showIcon
          closable
          style={{ marginBottom: '16px' }}
        />
      )}

      {computeFactor.isError && (
        <Alert
          message={`Failed to compute factor "${selectedFactor}"`}
          type="error"
          showIcon
          closable
          style={{ marginBottom: '16px' }}
        />
      )}

      <Card title="Available Factor Implementations" style={{ marginBottom: '16px' }}>
        <Spin spinning={availableLoading}>
          {availableData && (
            <div>
              {Object.entries(availableData.factors).map(([name, description]) => (
                <Tag key={name} color="green" style={{ margin: '4px' }}>
                  {name}: {description as string}
                </Tag>
              ))}
            </div>
          )}
        </Spin>
      </Card>

      <Card title="Database Factors">
        <Spin spinning={factorsLoading}>
          <Table
            columns={columns}
            dataSource={factors.map((f) => ({ ...f, key: f.id }))}
            rowKey="id"
          />
        </Spin>
      </Card>
    </div>
  )
}

export default FactorExplorer
