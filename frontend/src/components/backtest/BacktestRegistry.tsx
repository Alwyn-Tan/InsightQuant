import React from "react";
import { Alert, Button, Dropdown, Table } from "antd";
import { MoreOutlined, PlusOutlined } from "@ant-design/icons";
import { useLocation } from "wouter";
import { BacktestRun, useBacktests } from "../../api/backtests";

const formatStatus = (status: string) =>
  `${status.slice(0, 1).toUpperCase()}${status.slice(1)}`;

const formatMetric = (value: unknown) =>
  typeof value === "number" ? value.toFixed(2) : "-";

const BacktestRegistry: React.FC = () => {
  const [, navigate] = useLocation();
  const { data, isLoading } = useBacktests();
  const backtests = data?.backtests || [];

  const columns = [
    {
      title: "Run",
      dataIndex: "id",
      width: 84,
      render: (runId: number) => `#${runId}`,
    },
    {
      title: "Status",
      dataIndex: "status",
      width: 122,
      filters: [
        { text: "Pending", value: "pending" },
        { text: "Running", value: "running" },
        { text: "Completed", value: "completed" },
        { text: "Failed", value: "failed" },
      ],
      onFilter: (value: React.Key | boolean, run: BacktestRun) =>
        run.status === value,
      render: (status: string) => (
        <span className={`run-status run-status--${status}`}>
          <span aria-hidden="true" className="run-status__dot" />
          {formatStatus(status)}
        </span>
      ),
    },
    {
      title: "Strategy",
      key: "strategy",
      render: (_: unknown, run: BacktestRun) =>
        String(run.results?.strategy || `Strategy ${run.strategy_id}`),
    },
    {
      title: "Dataset",
      key: "dataset",
      render: (_: unknown, run: BacktestRun) =>
        String(run.results?.dataset_display_name || "Immutable snapshot"),
    },
    {
      title: "Coverage",
      key: "coverage",
      render: (_: unknown, run: BacktestRun) => {
        const start = run.results?.start_date as string | undefined;
        const end = run.results?.end_date as string | undefined;
        return start && end ? `${start} to ${end}` : "Pending validation";
      },
    },
    {
      title: "Sharpe",
      key: "sharpe",
      align: "right" as const,
      render: (_: unknown, run: BacktestRun) =>
        formatMetric(
          (run.results?.metrics as Record<string, unknown>)?.sharpe_ratio,
        ),
    },
    {
      title: "Max DD",
      key: "maxDrawdown",
      align: "right" as const,
      render: (_: unknown, run: BacktestRun) => {
        const value = (run.results?.metrics as Record<string, unknown>)
          ?.max_drawdown;
        return typeof value === "number" ? `${(value * 100).toFixed(1)}%` : "-";
      },
    },
    {
      title: "",
      key: "actions",
      width: 44,
      align: "right" as const,
      render: (_: unknown, run: BacktestRun) => (
        <span className="row-overflow-wrap" onClick={(event) => event.stopPropagation()}>
          <Dropdown
            menu={{
              items: [{ key: "open", label: "Open details" }],
              onClick: ({ key, domEvent }) => {
                domEvent.stopPropagation();
                if (key === "open") navigate(`/backtest/${run.id}`);
              },
            }}
            trigger={["click"]}
          >
            <Button
              className="row-overflow"
              type="text"
              size="small"
              icon={<MoreOutlined />}
              aria-label={`Actions for backtest ${run.id}`}
            />
          </Dropdown>
        </span>
      ),
    },
  ];

  return (
    <div className="backtests-page">
      <div className="page-toolbar">
        <div>
          <div className="eyebrow">Research ledger</div>
          <h1>Backtests</h1>
        </div>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => navigate("/strategies")}
        >
          New backtest
        </Button>
      </div>
      <section className="backtests-table" aria-label="Saved backtests">
        <Table
          columns={columns}
          dataSource={backtests}
          loading={isLoading}
          rowKey="id"
          size="middle"
          scroll={{ x: 960 }}
          pagination={{ pageSize: 12, hideOnSinglePage: true }}
          rowClassName="backtest-row"
          onRow={(run) => ({
            role: "link",
            tabIndex: 0,
            onClick: () => navigate(`/backtest/${run.id}`),
            onKeyDown: (event) => {
              if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                navigate(`/backtest/${run.id}`);
              }
            },
          })}
          locale={{
            emptyText: <Alert message="No saved runs" type="info" showIcon />,
          }}
        />
      </section>
    </div>
  );
};

export default BacktestRegistry;
