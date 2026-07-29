import React, { useEffect, useMemo, useState } from "react";
import { Button, Layout, Menu, Tooltip } from "antd";
import { Link, useLocation } from "wouter";
import {
  DashboardOutlined,
  DatabaseOutlined,
  LineChartOutlined,
  BarChartOutlined,
  ExperimentOutlined,
  CloseOutlined,
  LayoutOutlined,
  PlayCircleOutlined,
} from "@ant-design/icons";

const { Header, Sider } = Layout;

interface AppLayoutProps {
  children: React.ReactNode;
}

const AppLayout: React.FC<AppLayoutProps> = ({ children }) => {
  const [pathname] = useLocation();
  const [inspectorOpen, setInspectorOpen] = useState(false);
  const selectedNavigationKey = pathname.startsWith("/backtest/")
    ? "/backtests"
    : pathname;

  const workspace = useMemo(() => {
    if (pathname === "/datasets") {
      return { name: "Data research", detail: "Verified dataset catalogue" };
    }
    if (pathname === "/factors") {
      return { name: "Factor research", detail: "Definitions and coverage" };
    }
    if (pathname === "/strategies") {
      return { name: "Research run", detail: "Immutable run configuration" };
    }
    if (pathname.startsWith("/backtest/")) {
      return { name: "Backtest inspection", detail: "Run artifacts and provenance" };
    }
    if (pathname === "/backtests") {
      return { name: "Research ledger", detail: "Persisted backtest runs" };
    }
    return { name: "Research overview", detail: "Workspace status" };
  }, [pathname]);

  const pageTitle = useMemo(() => {
    if (pathname === "/datasets") return "Datasets";
    if (pathname === "/factors") return "Factor Explorer";
    if (pathname === "/strategies") return "Run Backtest";
    if (pathname.startsWith("/backtest/")) return "Backtest";
    if (pathname === "/backtests") return "Backtests";
    return "Workbench";
  }, [pathname]);

  useEffect(() => {
    document.title = `InsightQuant | ${pageTitle}`;
  }, [pageTitle]);

  const menuItems = [
    {
      key: "/",
      icon: <DashboardOutlined />,
      label: <Link to="/">Workbench</Link>,
    },
    {
      key: "/factors",
      icon: <ExperimentOutlined />,
      label: <Link to="/factors">Factor Explorer</Link>,
    },
    {
      key: "/datasets",
      icon: <DatabaseOutlined />,
      label: <Link to="/datasets">Datasets</Link>,
    },
    {
      key: "/strategies",
      icon: <LineChartOutlined />,
      label: <Link to="/strategies">Run Backtest</Link>,
    },
    {
      key: "/backtests",
      icon: <BarChartOutlined />,
      label: <Link to="/backtests">Backtests</Link>,
    },
  ];

  return (
    <Layout className="app-shell">
      <Sider width={220} className="app-sider">
          <div className="app-brand" aria-label="InsightQuant">
            <div>
              <strong>InsightQuant</strong>
            </div>
          </div>
          <Menu
            className="app-menu"
            mode="inline"
            selectedKeys={[selectedNavigationKey]}
            items={menuItems}
          />
      </Sider>
      <Layout className="workspace-shell">
        <Header className="research-context-bar">
          <div className="research-context-bar__identity">
            <span className="eyebrow">{workspace.name}</span>
            <span>{workspace.detail}</span>
          </div>
          <div className="research-context-bar__facts" aria-label="Research context">
            <span><b>Market</b> not selected</span>
            <span><b>Frequency</b> session data</span>
            <span><b>Experiment</b> none active</span>
          </div>
          <Tooltip title="Open workspace inspector">
            <Button
              type="text"
              icon={<LayoutOutlined />}
              aria-label="Open workspace inspector"
              onClick={() => setInspectorOpen(true)}
            />
          </Tooltip>
        </Header>
        <Layout className="app-shell__body">
          <Layout className="app-main">{children}</Layout>
        <aside
          className={
            inspectorOpen ? "workspace-inspector is-open" : "workspace-inspector"
          }
          aria-label="Workspace inspector"
        >
          <div className="workspace-inspector__header">
            <div>
              <span className="eyebrow">Workspace inspector</span>
              <strong>Research context</strong>
            </div>
            <Tooltip title="Close inspector">
              <Button
                type="text"
                size="small"
                icon={<CloseOutlined />}
                aria-label="Close inspector"
                onClick={() => setInspectorOpen(false)}
              />
            </Tooltip>
          </div>
          <dl className="inspector-list">
            <div><dt>Workspace</dt><dd>{workspace.name}</dd></div>
            <div><dt>Project</dt><dd>Local research</dd></div>
            <div><dt>Dataset</dt><dd>Selected in workspace</dd></div>
            <div><dt>Environment</dt><dd>Research only</dd></div>
          </dl>
          <div className="inspector-note">
            Source, version, and validation details stay attached to the selected dataset or run.
          </div>
          </aside>
        </Layout>
        <footer className="job-status-bar" aria-label="Job status">
          <span><PlayCircleOutlined /> Research environment ready</span>
          <span>Results remain labelled as research estimates.</span>
        </footer>
      </Layout>
    </Layout>
  );
};

export default AppLayout;
