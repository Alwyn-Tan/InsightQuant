import React, { useEffect, useMemo, useRef, useState } from "react";
import { Alert, Descriptions, Segmented, Spin } from "antd";
import {
  CandlestickSeries,
  ColorType,
  createChart,
  LineSeries,
  type IChartApi,
  type Time,
} from "lightweight-charts";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { InstrumentBar, useInstrumentBars } from "../../api/data";

interface InstrumentResearchPanelProps {
  datasetId: string;
  datasetName: string;
  instrumentId: string;
}

interface TechnicalBar extends InstrumentBar {
  drawdown: number;
  sma20: number | null;
  sma50: number | null;
  rsi14: number | null;
}

interface TechnicalSummary {
  latestClose: number;
  periodReturn: number;
  maxDrawdown: number;
  volatility20: number | null;
  sma20: number | null;
  sma50: number | null;
  rsi14: number | null;
}

const rollingAverage = (
  values: number[],
  index: number,
  window: number,
): number | null => {
  if (index < window - 1) return null;
  return (
    values
      .slice(index - window + 1, index + 1)
      .reduce((total, value) => total + value, 0) / window
  );
};

const buildTechnicalData = (
  bars: InstrumentBar[],
): { bars: TechnicalBar[]; summary: TechnicalSummary | null } => {
  if (bars.length === 0) return { bars: [], summary: null };

  const closes = bars.map((bar) => bar.close);
  let peak = closes[0];
  const enriched = bars.map((bar, index) => {
    peak = Math.max(peak, bar.close);
    const rsi14 =
      index < 14
        ? null
        : (() => {
            const changes = closes
              .slice(index - 14, index + 1)
              .map((close, position, source) =>
                position === 0 ? 0 : close - source[position - 1],
              )
              .slice(1);
            const gains = changes.map((change) => Math.max(change, 0));
            const losses = changes.map((change) => Math.max(-change, 0));
            const averageGain =
              gains.reduce((total, value) => total + value, 0) / gains.length;
            const averageLoss =
              losses.reduce((total, value) => total + value, 0) / losses.length;
            return averageLoss === 0
              ? 100
              : 100 - 100 / (1 + averageGain / averageLoss);
          })();
    return {
      ...bar,
      drawdown: bar.close / peak - 1,
      sma20: rollingAverage(closes, index, 20),
      sma50: rollingAverage(closes, index, 50),
      rsi14,
    };
  });
  const returns = closes
    .slice(1)
    .map((close, index) => close / closes[index] - 1)
    .slice(-20);
  const volatility20 =
    returns.length < 2
      ? null
      : (() => {
          const average =
            returns.reduce((total, value) => total + value, 0) / returns.length;
          const variance =
            returns.reduce(
              (total, value) => total + (value - average) ** 2,
              0,
            ) /
            (returns.length - 1);
          return Math.sqrt(variance) * Math.sqrt(252);
        })();
  const latest = enriched[enriched.length - 1];

  return {
    bars: enriched,
    summary: {
      latestClose: latest.close,
      periodReturn: latest.close / closes[0] - 1,
      maxDrawdown: Math.min(...enriched.map((bar) => bar.drawdown)),
      volatility20,
      sma20: latest.sma20,
      sma50: latest.sma50,
      rsi14: latest.rsi14,
    },
  };
};

const PriceChart: React.FC<{ bars: TechnicalBar[] }> = ({ bars }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container || bars.length === 0) return undefined;

    const chart = createChart(container, {
      width: container.clientWidth,
      height: 420,
      layout: {
        background: { type: ColorType.Solid, color: "#ffffff" },
        textColor: "#667085",
        fontFamily:
          "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace",
        fontSize: 11,
      },
      grid: {
        vertLines: { color: "#f0f1f3" },
        horzLines: { color: "#f0f1f3" },
      },
      rightPriceScale: { borderColor: "#dfe3e8" },
      timeScale: { borderColor: "#dfe3e8", timeVisible: false },
      crosshair: {
        vertLine: { color: "#a7b0bb" },
        horzLine: { color: "#a7b0bb" },
      },
    });
    chartRef.current = chart;
    const candles = chart.addSeries(CandlestickSeries, {
      upColor: "#0f766e",
      downColor: "#d9485f",
      borderVisible: false,
      wickUpColor: "#0f766e",
      wickDownColor: "#d9485f",
    });
    candles.setData(
      bars.map((bar) => ({
        time: bar.session_date as Time,
        open: bar.open,
        high: bar.high,
        low: bar.low,
        close: bar.close,
      })),
    );
    const sma20 = chart.addSeries(LineSeries, {
      color: "#d97706",
      lineWidth: 1,
      priceLineVisible: false,
      lastValueVisible: false,
    });
    sma20.setData(
      bars.flatMap((bar) =>
        bar.sma20 === null
          ? []
          : [{ time: bar.session_date as Time, value: bar.sma20 }],
      ),
    );
    const sma50 = chart.addSeries(LineSeries, {
      color: "#7c3aed",
      lineWidth: 1,
      priceLineVisible: false,
      lastValueVisible: false,
    });
    sma50.setData(
      bars.flatMap((bar) =>
        bar.sma50 === null
          ? []
          : [{ time: bar.session_date as Time, value: bar.sma50 }],
      ),
    );
    chart.timeScale().fitContent();

    const observer = new ResizeObserver((entries) =>
      chart.applyOptions({ width: entries[0].contentRect.width }),
    );
    observer.observe(container);
    return () => {
      observer.disconnect();
      chart.remove();
      chartRef.current = null;
    };
  }, [bars]);

  return (
    <div
      ref={containerRef}
      className="market-chart"
      aria-label="Interactive daily candlestick chart"
    />
  );
};

const formatPercent = (value: number | null) => {
  if (value === null) return "-";
  return `${value > 0 ? "+" : ""}${(value * 100).toFixed(2)}%`;
};

const InstrumentResearchPanel: React.FC<InstrumentResearchPanelProps> = ({
  datasetId,
  datasetName,
  instrumentId,
}) => {
  const [lookback, setLookback] = useState(252);
  const { data, error, isLoading } = useInstrumentBars(
    datasetId,
    instrumentId,
    lookback,
  );
  const technical = useMemo(
    () => buildTechnicalData(data?.bars || []),
    [data?.bars],
  );
  const summary = technical.summary;

  return (
    <section
      className="instrument-workspace"
      aria-labelledby="instrument-workspace-title"
    >
      <header className="instrument-workspace__header">
        <div>
          <div className="eyebrow">{datasetName}</div>
          <h2 id="instrument-workspace-title">{instrumentId}</h2>
        </div>
        <Segmented
          value={lookback}
          onChange={(value) => setLookback(Number(value))}
          options={[
            { label: "6M", value: 126 },
            { label: "1Y", value: 252 },
            { label: "3Y", value: 756 },
          ]}
        />
      </header>

      {error && (
        <Alert
          message="Unable to load market history"
          description={error.message}
          type="error"
          showIcon
        />
      )}

      <Spin spinning={isLoading}>
        {summary && (
          <>
            <div className="instrument-metrics">
              <div>
                <span>Last close</span>
                <strong>${summary.latestClose.toFixed(2)}</strong>
              </div>
              <div>
                <span>Period return</span>
                <strong
                  className={
                    summary.periodReturn >= 0 ? "positive" : "negative"
                  }
                >
                  {formatPercent(summary.periodReturn)}
                </strong>
              </div>
              <div>
                <span>Max drawdown</span>
                <strong className="negative">
                  {formatPercent(summary.maxDrawdown)}
                </strong>
              </div>
              <div>
                <span>20D volatility</span>
                <strong>{formatPercent(summary.volatility20)}</strong>
              </div>
            </div>

            <section className="chart-panel" aria-label="Price chart">
              <header className="chart-panel__header">
                <div>
                  <span className="eyebrow">Daily bars</span>
                  <h3>Price & trend</h3>
                </div>
                <div className="chart-legend">
                  <span className="chart-legend__item chart-legend__item--candles">Candles</span>
                  <span className="chart-legend__item chart-legend__item--sma20">SMA 20</span>
                  <span className="chart-legend__item chart-legend__item--sma50">SMA 50</span>
                </div>
              </header>
              <PriceChart bars={technical.bars} />
            </section>

            <div className="instrument-lower-grid">
              <section className="indicator-panel">
                <span className="eyebrow">Technical</span>
                <h3>Signal state</h3>
                <Descriptions column={1} size="small" colon={false}>
                  <Descriptions.Item label="20-session average">
                    {summary.sma20 === null
                      ? "-"
                      : `$${summary.sma20.toFixed(2)}`}
                  </Descriptions.Item>
                  <Descriptions.Item label="50-session average">
                    {summary.sma50 === null
                      ? "-"
                      : `$${summary.sma50.toFixed(2)}`}
                  </Descriptions.Item>
                  <Descriptions.Item label="14-session RSI">
                    {summary.rsi14 === null ? "-" : summary.rsi14.toFixed(1)}
                  </Descriptions.Item>
                </Descriptions>
              </section>
              <section className="drawdown-panel">
                <span className="eyebrow">Risk</span>
                <h3>Close drawdown</h3>
                <div className="drawdown-chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart
                      data={technical.bars}
                      margin={{ top: 8, right: 12, bottom: 0, left: -8 }}
                    >
                      <CartesianGrid stroke="#f0f1f3" vertical={false} />
                      <XAxis
                        dataKey="session_date"
                        minTickGap={48}
                        tick={{ fontSize: 10, fill: "#667085" }}
                      />
                      <YAxis
                        tickFormatter={(value) =>
                          `${(Number(value) * 100).toFixed(0)}%`
                        }
                        tick={{ fontSize: 10, fill: "#667085" }}
                      />
                      <Tooltip
                        formatter={(value) => formatPercent(Number(value))}
                        labelFormatter={(label) => String(label)}
                      />
                      <Line
                        type="monotone"
                        dataKey="drawdown"
                        stroke="#d9485f"
                        strokeWidth={1.5}
                        dot={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </section>
            </div>
          </>
        )}
      </Spin>
    </section>
  );
};

export default InstrumentResearchPanel;
