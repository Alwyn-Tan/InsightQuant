import React, { useMemo } from "react";
import {
  Alert,
  Button,
  Descriptions,
  Form,
  InputNumber,
  Select,
  Spin,
} from "antd";
import { useLocation } from "wouter";
import { useCreateBacktest } from "../../api/backtests";
import { useDatasets } from "../../api/data";
import { useStrategies } from "../../api/strategies";

const { Option } = Select;

interface RunFormValues {
  strategy_id: number;
  dataset_id: string;
  initial_capital: number;
  transaction_costs: number;
}

const StrategyBuilder: React.FC = () => {
  const [form] = Form.useForm<RunFormValues>();
  const [, navigate] = useLocation();

  const { data: strategiesData, isLoading: strategiesLoading } =
    useStrategies();
  const { data: datasetsData, isLoading: datasetsLoading } = useDatasets();
  const createBacktest = useCreateBacktest();

  const selectedDatasetId = Form.useWatch("dataset_id", form);
  const selectedDataset = useMemo(
    () =>
      datasetsData?.datasets.find(
        (dataset) => dataset.dataset_id === selectedDatasetId,
      ),
    [datasetsData, selectedDatasetId],
  );

  const onFinish = (values: RunFormValues) => {
    createBacktest.mutate(
      {
        strategy_id: values.strategy_id,
        dataset_id: values.dataset_id,
        parameters: {
          initial_capital: Number(values.initial_capital),
          transaction_costs: Number(values.transaction_costs),
        },
      },
      {
        onSuccess: (backtest) => {
          navigate(`/backtest/${backtest.id}`);
        },
      },
    );
  };

  const dbStrategies = strategiesData?.strategies || [];
  const datasets = datasetsData?.datasets || [];

  return (
    <div className="run-backtest-page">
      <h1>Run Backtest</h1>

      {createBacktest.isSuccess && (
        <Alert
          message="Backtest submitted"
          description="The immutable dataset and run parameters were saved before the worker started."
          type="success"
          showIcon
          closable
          style={{ marginBottom: "16px" }}
        />
      )}

      {createBacktest.isError && (
        <Alert
          message="Backtest submission failed"
          description={createBacktest.error.message}
          type="error"
          showIcon
          closable
          style={{ marginBottom: "16px" }}
        />
      )}

      <div className="run-backtest-workspace">
        <section className="run-backtest-form" aria-labelledby="run-configuration-title">
          <header className="workspace-section-heading">
            <span className="eyebrow">Run configuration</span>
            <h2 id="run-configuration-title">Research run</h2>
          </header>
          <Form form={form} layout="vertical" onFinish={onFinish}>
              <Form.Item
                label="Strategy"
                name="strategy_id"
                rules={[
                  { required: true, message: "Please select a strategy" },
                ]}
              >
                <Select
                  placeholder="Select a persisted strategy"
                  loading={strategiesLoading}
                >
                  {dbStrategies.map((strategy) => (
                    <Option key={strategy.id} value={strategy.id}>
                      {strategy.name}
                    </Option>
                  ))}
                </Select>
              </Form.Item>

              <Form.Item
                label="Immutable Dataset"
                name="dataset_id"
                rules={[{ required: true, message: "Please select a dataset" }]}
              >
                <Select
                  placeholder="Select a verified snapshot"
                  loading={datasetsLoading}
                >
                  {datasets.map((dataset) => (
                    <Option key={dataset.dataset_id} value={dataset.dataset_id}>
                      {dataset.display_name} ({dataset.coverage_start} to{" "}
                      {dataset.coverage_end})
                    </Option>
                  ))}
                </Select>
              </Form.Item>

              <Form.Item
                label="Initial Capital"
                name="initial_capital"
                initialValue={1_000_000}
              >
                <InputNumber<number>
                  min={1}
                  precision={2}
                  prefix="$"
                  formatter={(value) =>
                    value === undefined || value === null
                      ? ""
                      : Number(value).toLocaleString("en-US", {
                          minimumFractionDigits: 2,
                          maximumFractionDigits: 2,
                        })
                  }
                  parser={(value) =>
                    Number((value || "").replace(/[^\d.-]/g, ""))
                  }
                  style={{ width: "100%" }}
                />
              </Form.Item>

              <Form.Item
                label="Transaction Cost Rate"
                name="transaction_costs"
                initialValue={0.001}
              >
                <InputNumber<number>
                  min={0}
                  max={0.1}
                  step={0.0001}
                  precision={4}
                  formatter={(value) =>
                    value === undefined || value === null
                      ? ""
                      : `${(Number(value) * 100).toFixed(2)}%`
                  }
                  parser={(value) =>
                    Number((value || "").replace("%", "")) / 100
                  }
                  style={{ width: "100%" }}
                />
              </Form.Item>

              <Form.Item>
                <Button
                  type="primary"
                  htmlType="submit"
                  loading={createBacktest.isPending}
                >
                  Submit Run
                </Button>
              </Form.Item>
          </Form>
        </section>

        <aside className="run-dataset-preview" aria-labelledby="dataset-preview-title">
          <header className="workspace-section-heading">
            <span className="eyebrow">Immutable input</span>
            <h2 id="dataset-preview-title">Dataset coverage</h2>
          </header>
          <Spin spinning={datasetsLoading}>
            {selectedDataset ? (
              <Descriptions column={1} size="small" colon={false}>
                  <Descriptions.Item label="Dataset">
                    {selectedDataset.display_name}
                  </Descriptions.Item>
                  <Descriptions.Item label="Coverage">
                    {selectedDataset.coverage_start} to{" "}
                    {selectedDataset.coverage_end}
                  </Descriptions.Item>
                  <Descriptions.Item label="Instruments">
                    {selectedDataset.instruments.join(", ")}
                  </Descriptions.Item>
                  <Descriptions.Item label="Frequency">
                    {selectedDataset.frequency}
                  </Descriptions.Item>
                  <Descriptions.Item label="Provider">
                    {selectedDataset.provider}
                  </Descriptions.Item>
                  <Descriptions.Item label="Bars">
                    {selectedDataset.row_count.toLocaleString()}
                  </Descriptions.Item>
                <Descriptions.Item label="Validation">
                  {selectedDataset.warnings.length === 0 ? (
                    <span className="validation-state validation-state--clear">
                      <span aria-hidden="true" /> No validation warnings
                    </span>
                  ) : (
                    <span className="validation-state validation-state--warning">
                      <span aria-hidden="true" /> {selectedDataset.warnings.length} warning(s)
                    </span>
                  )}
                </Descriptions.Item>
              </Descriptions>
            ) : (
              <p className="workspace-empty-copy">
                Select a dataset to review its fixed coverage and validation warnings.
              </p>
            )}
          </Spin>
        </aside>
      </div>
    </div>
  );
};

export default StrategyBuilder;
