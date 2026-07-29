import React, { useMemo, useState } from "react";
import {
  Alert,
  Button,
  Card,
  Descriptions,
  Spin,
  Statistic,
  Table,
  Tabs,
} from "antd";
import { ArrowLeftOutlined } from "@ant-design/icons";
import { useLocation, useParams } from "wouter";
import {
  useBacktest,
  useBacktestArtifact,
  useBacktestArtifactSummary,
} from "../../api/backtests";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

type LedgerRecord = Record<string, unknown>;
type TimeSeries = Record<string, number>;
type HoldingsSeries = Record<string, Record<string, number>>;

const formatStatus = (status: string) =>
  `${status.slice(0, 1).toUpperCase()}${status.slice(1)}`;

const DISPLAY_LABELS: Record<string, string> = {
  alpha: "Alpha",
  annualized_return: "Annualized return",
  annualized_turnover: "Annualized turnover",
  avg_loss: "Average loss",
  avg_win: "Average win",
  benchmark_return: "Benchmark return",
  beta: "Beta",
  calmar_ratio: "Calmar ratio",
  cumulative_return: "Cumulative return",
  cvar_95: "CVaR (95%)",
  decision_time: "Decision time",
  difference: "Difference",
  end_date: "End date",
  ending_cash: "Ending cash",
  ending_equity: "Ending equity",
  ending_holdings_value: "Ending holdings value",
  fill_time: "Execution time",
  information_ratio: "Information ratio",
  initial_cash: "Initial cash",
  kurtosis: "Kurtosis",
  marked_equity: "Marked equity",
  max_drawdown: "Maximum drawdown",
  max_drawdown_peak_date: "Drawdown peak",
  max_drawdown_trough_date: "Drawdown trough",
  modeled_fees: "Modeled fees",
  num_periods: "Periods",
  omega_ratio: "Omega ratio",
  order_time: "Order time",
  periods_per_year: "Periods per year",
  profit_factor: "Profit factor",
  reconciled: "Reconciled",
  risk_free_rate: "Risk-free rate",
  sharpe_ratio: "Sharpe ratio",
  signal_time: "Signal calculation",
  skewness: "Skewness",
  sortino_ratio: "Sortino ratio",
  start_date: "Start date",
  tail_ratio: "Tail ratio",
  tolerance: "Tolerance",
  total_return: "Total return",
  tracking_error: "Tracking error",
  turnover: "Turnover",
  var_95: "VaR (95%)",
  volatility: "Volatility",
  win_rate: "Win rate",
};

const PERCENTAGE_KEYS = new Set([
  "alpha",
  "annualized_return",
  "avg_loss",
  "avg_win",
  "benchmark_return",
  "cumulative_return",
  "cvar_95",
  "max_drawdown",
  "total_return",
  "tracking_error",
  "transaction_costs",
  "turnover",
  "annualized_turnover",
  "var_95",
  "volatility",
  "win_rate",
]);

const CURRENCY_KEYS = new Set([
  "difference",
  "ending_cash",
  "ending_equity",
  "ending_holdings_value",
  "initial_cash",
  "initial_capital",
  "marked_equity",
  "modeled_fees",
  "tolerance",
]);

const formatLabel = (key: string) =>
  DISPLAY_LABELS[key] ||
  key.replace(/_/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

const formatToken = (value: string) =>
  value
    .toLowerCase()
    .replace(/_/g, " ")
    .replace(/^\w/, (letter) => letter.toUpperCase());

const formatDisplayValue = (key: string, value: unknown, precision = 4) => {
  if (value === null || value === undefined) return "-";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "string") {
    if (key.endsWith("_date")) return value.slice(0, 10);
    return value.includes("_") ? formatToken(value) : value;
  }
  if (typeof value !== "number") return String(value);
  if (!Number.isFinite(value)) return "-";
  if (PERCENTAGE_KEYS.has(key)) return `${(value * 100).toFixed(2)}%`;
  if (CURRENCY_KEYS.has(key)) {
    return value.toLocaleString(undefined, {
      style: "currency",
      currency: "USD",
      maximumFractionDigits: 2,
    });
  }
  if (key === "num_periods" || key === "periods_per_year") {
    return value.toFixed(0);
  }
  return value.toFixed(precision);
};

const asRecords = (data: unknown): LedgerRecord[] =>
  Array.isArray(data) ? data : [];

const BacktestResults: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [, navigate] = useLocation();
  const backtestId = Number(id || 0);
  const [activeTab, setActiveTab] = useState("overview");

  const {
    data: backtest,
    isLoading: backtestLoading,
    error: backtestError,
  } = useBacktest(backtestId);
  const completed = backtest?.status === "completed";
  const { data: artifactSummary } = useBacktestArtifactSummary(
    backtestId,
    completed,
  );
  const equityArtifact = useBacktestArtifact(
    backtestId,
    "portfolio_value",
    completed && activeTab === "equity",
  );
  const holdingsArtifact = useBacktestArtifact(
    backtestId,
    "holdings",
    completed && activeTab === "holdings",
  );
  const ordersArtifact = useBacktestArtifact(
    backtestId,
    "orders",
    completed && activeTab === "activity",
  );
  const rejectedOrdersArtifact = useBacktestArtifact(
    backtestId,
    "rejected_orders",
    completed && activeTab === "activity",
  );
  const fillsArtifact = useBacktestArtifact(
    backtestId,
    "fills",
    completed && activeTab === "activity",
  );

  const metrics =
    (backtest?.results?.metrics as Record<string, unknown> | undefined) || {};
  const timing =
    (backtest?.results?.timing as Record<string, string> | undefined) || {};
  const reconciliation =
    (backtest?.results?.reconciliation as
      | Record<string, unknown>
      | undefined) || {};
  const equityData = useMemo(() => {
    const values = (equityArtifact.data?.data || {}) as TimeSeries;
    return Object.entries(values).map(([date, value]) => ({
      date: date.slice(0, 10),
      value,
    }));
  }, [equityArtifact.data]);
  const holdings = (holdingsArtifact.data?.data || {}) as HoldingsSeries;
  const latestHoldings = useMemo(() => {
    const latestDate = Object.keys(holdings).sort().at(-1);
    if (!latestDate) return [];
    return Object.entries(holdings[latestDate]).map(([ticker, value]) => ({
      ticker,
      value,
    }));
  }, [holdings]);
  const orders = asRecords(ordersArtifact.data?.data);
  const rejectedOrders = asRecords(rejectedOrdersArtifact.data?.data);
  const fills = asRecords(fillsArtifact.data?.data);
  const totalFees = fills.reduce(
    (total, fill) => total + Number(fill.fee || 0),
    0,
  );
  const parameterSummary = Object.entries(backtest?.parameters || {})
    .map(([key, value]) => `${formatLabel(key)}: ${formatDisplayValue(key, value)}`)
    .join("  |  ");

  return (
    <div className="backtest-results">
      <div className="page-toolbar">
        <h1>Backtest #{id}</h1>
        <Button
          icon={<ArrowLeftOutlined />}
          onClick={() => navigate("/backtests")}
        >
          Return to Backtests
        </Button>
      </div>

      {backtestError && (
        <Alert
          message="Unable to load backtest"
          description={backtestError.message}
          type="error"
          showIcon
        />
      )}

      <Spin spinning={backtestLoading}>
        {backtest && (
          <>
            <section className="backtest-context" aria-label="Backtest context">
              <Descriptions column={{ xs: 1, sm: 2, lg: 4 }} size="small">
                <Descriptions.Item label="Status">
                  <span className={`run-status run-status--${backtest.status}`}>
                    <span aria-hidden="true" className="run-status__dot" />
                    {formatStatus(backtest.status)}
                  </span>
                </Descriptions.Item>
                <Descriptions.Item label="Strategy">
                  {(backtest.results?.strategy as string) ||
                    backtest.strategy_id}
                </Descriptions.Item>
                <Descriptions.Item label="Dataset">
                  {String(
                    backtest.results?.dataset_display_name ||
                      "Immutable snapshot",
                  )}
                </Descriptions.Item>
                <Descriptions.Item label="Started">
                  {backtest.started_at
                    ? new Date(backtest.started_at).toLocaleString()
                    : "Pending"}
                </Descriptions.Item>
              </Descriptions>
            </section>

            {backtest.status === "failed" && (
              <Alert
                message="Backtest failed"
                description={
                  backtest.error_message || "No failure detail was recorded."
                }
                type="error"
                showIcon
                style={{ marginBottom: 16 }}
              />
            )}

            <Tabs
              activeKey={activeTab}
              onChange={setActiveTab}
              items={[
                {
                  key: "overview",
                  label: "Overview",
                  children: (
                    <>
                      <Card title="Metrics" style={{ marginBottom: 16 }}>
                        <Descriptions
                          column={{ xs: 1, sm: 2, lg: 3 }}
                          size="small"
                        >
                          {Object.entries(metrics).map(([key, value]) => (
                            <Descriptions.Item key={key} label={formatLabel(key)}>
                              {formatDisplayValue(key, value)}
                            </Descriptions.Item>
                          ))}
                        </Descriptions>
                      </Card>
                      <Card title="Assumptions">
                        <Descriptions column={{ xs: 1, sm: 2 }} size="small">
                          {Object.entries(timing).map(([key, value]) => (
                            <Descriptions.Item key={key} label={formatLabel(key)}>
                              {formatDisplayValue(key, value)}
                            </Descriptions.Item>
                          ))}
                          <Descriptions.Item label="Output label">
                            {formatDisplayValue(
                              "output_label",
                              (backtest.results?.output_label as string) ||
                                "RESEARCH_ESTIMATE",
                            )}
                          </Descriptions.Item>
                          <Descriptions.Item label="Parameters">
                            <span className="backtest-parameter-summary">
                              {parameterSummary || "No overrides"}
                            </span>
                          </Descriptions.Item>
                        </Descriptions>
                      </Card>
                      <Card
                        title="Final Reconciliation"
                        style={{ marginTop: 16 }}
                      >
                        <Descriptions
                          column={{ xs: 1, sm: 2, lg: 4 }}
                          size="small"
                        >
                          {Object.entries(reconciliation).map(
                            ([key, value]) => (
                              <Descriptions.Item key={key} label={formatLabel(key)}>
                                {formatDisplayValue(key, value, 6)}
                              </Descriptions.Item>
                            ),
                          )}
                        </Descriptions>
                      </Card>
                    </>
                  ),
                },
                {
                  key: "equity",
                  label: `Equity (${
                    artifactSummary?.artifacts.portfolio_value?.count || 0
                  })`,
                  children: equityArtifact.isLoading ? (
                    <Spin />
                  ) : (
                    <Card title="Portfolio Value">
                      <div style={{ height: 360 }}>
                        <ResponsiveContainer width="100%" height="100%">
                          <LineChart
                            data={equityData}
                            margin={{ top: 10, right: 24, bottom: 0, left: 24 }}
                          >
                            <CartesianGrid stroke="#e1e5e0" />
                            <XAxis dataKey="date" minTickGap={48} />
                            <YAxis
                              tickFormatter={(value) =>
                                `$${Number(value).toLocaleString()}`
                              }
                              width={100}
                            />
                            <Tooltip
                              formatter={(value) =>
                                `$${Number(value).toLocaleString()}`
                              }
                            />
                            <Line
                              type="monotone"
                              dataKey="value"
                              stroke="#087c6b"
                              dot={false}
                              strokeWidth={2}
                            />
                          </LineChart>
                        </ResponsiveContainer>
                      </div>
                    </Card>
                  ),
                },
                {
                  key: "holdings",
                  label: `Holdings (${
                    artifactSummary?.artifacts.holdings?.count || 0
                  })`,
                  children: holdingsArtifact.isLoading ? (
                    <Spin />
                  ) : holdingsArtifact.isError ? (
                    <Alert
                      message="No holdings artifact is available for this run."
                      type="info"
                    />
                  ) : (
                    <Table
                      dataSource={latestHoldings}
                      rowKey="ticker"
                      pagination={false}
                      columns={[
                        { title: "Instrument", dataIndex: "ticker" },
                        {
                          title: "Marked Value",
                          dataIndex: "value",
                          align: "right",
                          render: (value: number) =>
                            `$${value.toLocaleString(undefined, {
                              maximumFractionDigits: 2,
                            })}`,
                        },
                      ]}
                    />
                  ),
                },
                {
                  key: "activity",
                  label: `Activity (${
                    artifactSummary?.artifacts.fills?.count || 0
                  })`,
                  children:
                    ordersArtifact.isLoading ||
                    rejectedOrdersArtifact.isLoading ||
                    fillsArtifact.isLoading ? (
                      <Spin />
                    ) : (
                      <>
                        <Card style={{ marginBottom: 16 }}>
                          <Statistic
                            title="Modeled Fees"
                            value={totalFees}
                            precision={2}
                            prefix="$"
                          />
                        </Card>
                        <Card title="Fills" style={{ marginBottom: 16 }}>
                          <Table
                            dataSource={fills}
                            rowKey={(_, index) => `fill-${index}`}
                            size="small"
                            scroll={{ x: 720 }}
                            pagination={{ pageSize: 20 }}
                            columns={[
                              { title: "Fill Date", dataIndex: "fill_date" },
                              { title: "Instrument", dataIndex: "ticker" },
                              { title: "Side", dataIndex: "side" },
                              {
                                title: "Shares",
                                dataIndex: "shares",
                                align: "right",
                              },
                              {
                                title: "Price",
                                dataIndex: "fill_price",
                                align: "right",
                              },
                              {
                                title: "Fee",
                                dataIndex: "fee",
                                align: "right",
                              },
                            ]}
                          />
                        </Card>
                        <Card title="Orders">
                          <Table
                            dataSource={orders}
                            rowKey={(_, index) => `order-${index}`}
                            size="small"
                            scroll={{ x: 720 }}
                            pagination={{ pageSize: 20 }}
                            columns={[
                              {
                                title: "Signal Date",
                                dataIndex: "signal_date",
                              },
                              { title: "Order Time", dataIndex: "order_time" },
                              {
                                title: "Execution Date",
                                dataIndex: "execution_date",
                              },
                              { title: "Instrument", dataIndex: "ticker" },
                              {
                                title: "Current Weight",
                                dataIndex: "current_weight",
                                align: "right",
                              },
                              {
                                title: "Target Weight",
                                dataIndex: "target_weight",
                                align: "right",
                              },
                            ]}
                          />
                        </Card>
                        {rejectedOrders.length > 0 && (
                          <Card
                            title="Rejected Orders"
                            style={{ marginTop: 16 }}
                          >
                            <Table
                              dataSource={rejectedOrders}
                              rowKey={(_, index) => `rejected-order-${index}`}
                              size="small"
                              scroll={{ x: 720 }}
                              pagination={{ pageSize: 20 }}
                              columns={[
                                {
                                  title: "Signal Date",
                                  dataIndex: "signal_date",
                                },
                                { title: "Instrument", dataIndex: "ticker" },
                                { title: "Reason", dataIndex: "reason" },
                                {
                                  title: "Current Weight",
                                  dataIndex: "current_weight",
                                  align: "right",
                                },
                                {
                                  title: "Target Weight",
                                  dataIndex: "target_weight",
                                  align: "right",
                                },
                              ]}
                            />
                          </Card>
                        )}
                      </>
                    ),
                },
              ]}
            />
          </>
        )}
      </Spin>
    </div>
  );
};

export default BacktestResults;
