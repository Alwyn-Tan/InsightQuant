import React from "react";
import { Alert, Button, Spin, Statistic, Table } from "antd";
import {
  ArrowDownOutlined,
  ArrowUpOutlined,
  PlusOutlined,
} from "@ant-design/icons";
import { useLocation } from "wouter";
import { BacktestRun, useBacktests } from "../../api/backtests";
import { useStrategies } from "../../api/strategies";

const formatStatus = (status: string) =>
  `${status.slice(0, 1).toUpperCase()}${status.slice(1)}`;

const Dashboard: React.FC = () => {
  const [, navigate] = useLocation();
  const { data: backtestsData, isLoading: backtestsLoading } = useBacktests();
  const { data: strategiesData, isLoading: strategiesLoading } =
    useStrategies();

  const backtests = backtestsData?.backtests || [];
  const strategies = strategiesData?.strategies || [];

  // Calculate statistics from real data
  const totalBacktests = backtests.length;
  const activeStrategies = strategies.length;
  const completedBacktests = backtests.filter(
    (b) => b.status === "completed",
  ).length;
  const inFlightBacktests = backtests.filter(
    (backtest) => backtest.status === "pending" || backtest.status === "running",
  ).length;

  // Find best Sharpe ratio from completed backtests
  let bestSharpe = 0;
  let maxDrawdown = 0;

  backtests.forEach((backtest) => {
    const metrics = backtest.results?.metrics as
      | Record<string, unknown>
      | undefined;
    if (metrics) {
      const sharpe = (metrics.sharpe_ratio as number) || 0;
      const dd = (metrics.max_drawdown as number) || 0;
      if (sharpe > bestSharpe) bestSharpe = sharpe;
      if (dd < maxDrawdown) maxDrawdown = dd;
    }
  });

  const columns = [
    {
      title: "Run",
      dataIndex: "id",
      width: 76,
      render: (runId: number) => `#${runId}`,
    },
    {
      title: "Status",
      dataIndex: "status",
      width: 112,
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
      render: (_: unknown, run: BacktestRun) => {
        const metrics = run.results?.metrics as
          | Record<string, unknown>
          | undefined;
        const sharpe = metrics?.sharpe_ratio;
        return typeof sharpe === "number" ? sharpe.toFixed(2) : "-";
      },
    },
  ];

  return (
    <div className="dashboard-page">
      <div className="dashboard-header">
        <div>
          <div className="eyebrow">Research overview</div>
          <h1>Workbench</h1>
          <p>Inspect persisted research objects and move directly into the next run.</p>
        </div>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => navigate("/strategies")}>
          New backtest
        </Button>
      </div>

      <Spin spinning={backtestsLoading || strategiesLoading}>
        <section className="dashboard-metrics" aria-label="Research metrics">
          <div className="metric-cell"><Statistic title="Saved runs" value={totalBacktests} /></div>
          <div className="metric-cell"><Statistic title="Strategies" value={activeStrategies} /></div>
          <div className="metric-cell"><Statistic title="Completed" value={completedBacktests} /></div>
          <div className="metric-cell"><Statistic title="In progress" value={inFlightBacktests} /></div>
          {bestSharpe > 0 && (
            <div className="metric-cell">
              <Statistic
                title="Best in-sample Sharpe"
                value={bestSharpe}
                precision={2}
                prefix={<ArrowUpOutlined />}
              />
            </div>
          )}
          {maxDrawdown < 0 && (
            <div className="metric-cell metric-cell--attention">
              <Statistic
                title="Worst drawdown"
                value={maxDrawdown * 100}
                precision={1}
                suffix="%"
                prefix={<ArrowDownOutlined />}
              />
            </div>
          )}
        </section>

        <div className="dashboard-grid">
          <section className="dashboard-table-panel" aria-labelledby="saved-runs-title">
            <div className="section-heading">
              <div><span className="eyebrow">Research ledger</span><h2 id="saved-runs-title">Saved runs</h2></div>
              <Button type="link" onClick={() => navigate("/backtests")}>View all</Button>
            </div>
            <Table
              columns={columns}
              dataSource={backtests}
              rowKey="id"
              size="middle"
              scroll={{ x: 900 }}
              pagination={{ pageSize: 10, hideOnSinglePage: true }}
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
              locale={{ emptyText: <Alert message="No saved runs" type="info" showIcon /> }}
            />
          </section>
          <section className="dashboard-strategies" aria-labelledby="strategies-title">
            <div className="section-heading">
              <div><span className="eyebrow">Definitions</span><h2 id="strategies-title">Strategies</h2></div>
            </div>
            {strategies.length > 0 ? (
              <div>
              {strategies.map((strategy) => (
                <div className="strategy-summary" key={strategy.id}>
                  <strong>{strategy.name}</strong>
                  <span>{strategy.rebalancing_frequency}</span>
                </div>
              ))}
            </div>
          ) : (
            <Alert message="No strategies configured yet." type="info" />
          )}
          </section>
        </div>
      </Spin>
    </div>
  );
};

export default Dashboard;
