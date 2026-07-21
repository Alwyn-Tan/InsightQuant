import React from 'react'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { Layout } from 'antd'
import AppLayout from './components/layout/AppLayout'
import Dashboard from './components/dashboard/Dashboard'
import FactorExplorer from './components/factors/FactorExplorer'
import StrategyBuilder from './components/strategies/StrategyBuilder'
import BacktestResults from './components/backtest/BacktestResults'
import ComplianceCenter from './components/compliance/ComplianceCenter'

const { Content } = Layout

function App() {
  return (
    <BrowserRouter>
      <AppLayout>
        <Content style={{ margin: '24px', minHeight: 280 }}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/factors" element={<FactorExplorer />} />
            <Route path="/strategies" element={<StrategyBuilder />} />
            <Route path="/backtest/:id" element={<BacktestResults />} />
            <Route path="/compliance" element={<ComplianceCenter />} />
          </Routes>
        </Content>
      </AppLayout>
    </BrowserRouter>
  )
}

export default App
