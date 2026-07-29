import React from "react";
import { Alert, Spin, Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useFactors } from "../../api/factors";

const formatCategory = (category: string) => {
  if (category === "cross_sectional") return "Cross-sectional";
  if (category === "time_series") return "Time series";
  return category.replace(/_/g, " ");
};

const FactorExplorer: React.FC = () => {
  const {
    data: factorsData,
    isLoading: factorsLoading,
    error: factorsError,
  } = useFactors();

  const columns: ColumnsType<Record<string, unknown>> = [
    { title: "Name", dataIndex: "name", key: "name" },
    { title: "Description", dataIndex: "description", key: "description" },
    {
      title: "Category",
      dataIndex: "category",
      key: "category",
      render: (category: string) => formatCategory(category),
    },
  ];

  const factors = factorsData?.factors || [];

  return (
    <div>
      <h1>Factor Explorer</h1>

      {factorsError && (
        <Alert
          message="Error loading factors"
          description={factorsError.message}
          type="error"
          style={{ marginBottom: "16px" }}
        />
      )}

      <section className="factor-table" aria-label="Supported factors">
        <div className="table-section-heading">
          <span className="eyebrow">Factor library</span>
          <h2>Supported factors</h2>
        </div>
        <Spin spinning={factorsLoading}>
          <Table
            columns={columns}
            dataSource={factors.map((f) => ({ ...f, key: f.id }))}
            rowKey="id"
          />
        </Spin>
      </section>
    </div>
  );
};

export default FactorExplorer;
