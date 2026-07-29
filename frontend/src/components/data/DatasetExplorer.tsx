import React, { useEffect, useState } from "react";
import { Alert, Button, Empty, Spin, Tooltip, Typography } from "antd";
import { CheckCircleFilled, ReloadOutlined } from "@ant-design/icons";
import { DatasetSummary, useDatasets } from "../../api/data";
import InstrumentResearchPanel from "./InstrumentResearchPanel";

const formatAdjustmentPolicy = (policy: string) => policy.replace(/_/g, " ");

const DatasetWorkspace: React.FC<{ dataset: DatasetSummary }> = ({
  dataset,
}) => {
  const [instrumentId, setInstrumentId] = useState(dataset.instruments[0]);

  useEffect(() => {
    if (!dataset.instruments.includes(instrumentId))
      setInstrumentId(dataset.instruments[0]);
  }, [dataset, instrumentId]);

  return (
    <div className="dataset-workspace">
      <section
        className="dataset-identity"
        aria-labelledby={`dataset-${dataset.dataset_profile_id}`}
      >
        <div className="dataset-identity__heading">
          <div>
            <div className="eyebrow">Data catalogue / verified snapshot</div>
            <h1 id={`dataset-${dataset.dataset_profile_id}`}>
              {dataset.display_name}
            </h1>
          </div>
          <span className="dataset-verification">
            <CheckCircleFilled aria-hidden="true" />
            Verified
          </span>
        </div>
        <div className="dataset-stat-strip">
          <div>
            <span>Coverage</span>
            <strong>
              {dataset.coverage_start}
              <small> to </small>
              {dataset.coverage_end}
            </strong>
          </div>
          <div>
            <span>Observations</span>
            <strong>{dataset.row_count.toLocaleString()}</strong>
          </div>
          <div>
            <span>Universe</span>
            <strong>{dataset.instruments.length} instruments</strong>
          </div>
          <div>
            <span>Prepared</span>
            <strong>
              {new Date(dataset.prepared_at_utc).toLocaleDateString()}
            </strong>
          </div>
        </div>
        <div className="dataset-provenance">
          <span>
            {dataset.provider} / {dataset.frequency} /{" "}
            {formatAdjustmentPolicy(dataset.adjustment_policy)}
          </span>
          <Typography.Text
            copyable={{ text: dataset.dataset_id }}
            className="mono-value"
          >
            {dataset.dataset_id}
          </Typography.Text>
        </div>
      </section>

      <div className="dataset-research-grid">
        <aside className="instrument-rail" aria-label="Dataset instruments">
          <div className="instrument-rail__header">
            <div>
              <span className="eyebrow">Universe</span>
              <h2>Instruments</h2>
            </div>
            <span>{dataset.instruments.length}</span>
          </div>
          <nav className="instrument-list">
            {dataset.instruments.map((instrument) => (
              <button
                key={instrument}
                type="button"
                className={
                  instrument === instrumentId
                    ? "instrument-list__item is-selected"
                    : "instrument-list__item"
                }
                onClick={() => setInstrumentId(instrument)}
              >
                <span>{instrument}</span>
              </button>
            ))}
          </nav>
          <div className="validation-summary">
            <span className="eyebrow">Validation</span>
            <strong>
              {dataset.warnings.length === 0
                ? "Clear"
                : `${dataset.warnings.length} warning${
                    dataset.warnings.length === 1 ? "" : "s"
                  }`}
            </strong>
            {dataset.warnings.map((warning) => (
              <span className="validation-warning" key={warning.code}>
                <span aria-hidden="true" />
                {warning.code}
              </span>
            ))}
          </div>
        </aside>

        <InstrumentResearchPanel
          datasetId={dataset.dataset_id}
          datasetName={dataset.display_name}
          instrumentId={instrumentId}
        />
      </div>
    </div>
  );
};

const DatasetExplorer: React.FC = () => {
  const { data, error, isLoading, isFetching, refetch } = useDatasets();
  const datasets = data?.datasets || [];

  return (
    <div className="dataset-page">
      <div className="page-toolbar">
        <div>
          <span className="eyebrow">Research data</span>
          <h1>Datasets</h1>
        </div>
        <Tooltip title="Refresh datasets">
          <Button
            type="text"
            icon={<ReloadOutlined />}
            loading={isFetching}
            aria-label="Refresh datasets"
            onClick={() => void refetch()}
          />
        </Tooltip>
      </div>

      {error && (
        <Alert
          message="Unable to load datasets"
          description={error.message}
          type="error"
          showIcon
        />
      )}

      <Spin spinning={isLoading}>
        {datasets.length === 0 ? (
          <div className="empty-workspace">
            <Empty description="No verified datasets" />
          </div>
        ) : (
          datasets.map((dataset) => (
            <DatasetWorkspace
              key={dataset.dataset_profile_id}
              dataset={dataset}
            />
          ))
        )}
      </Spin>
    </div>
  );
};

export default DatasetExplorer;
