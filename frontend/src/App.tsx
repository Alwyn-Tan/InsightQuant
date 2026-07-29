import { Layout } from 'antd'
import { Route, Switch } from 'wouter'
import AppLayout from './components/layout/AppLayout'
import Dashboard from './components/dashboard/Dashboard'
import FactorExplorer from './components/factors/FactorExplorer'
import DatasetExplorer from './components/data/DatasetExplorer'
import StrategyBuilder from './components/strategies/StrategyBuilder'
import BacktestRegistry from './components/backtest/BacktestRegistry'
import BacktestResults from './components/backtest/BacktestResults'

const { Content } = Layout

function App() {
  return (
    <AppLayout>
      <Content className="app-content">
        <Switch>
          <Route path="/" component={Dashboard} />
          <Route path="/factors" component={FactorExplorer} />
          <Route path="/datasets" component={DatasetExplorer} />
          <Route path="/strategies" component={StrategyBuilder} />
          <Route path="/backtests" component={BacktestRegistry} />
          <Route path="/backtest/:id" component={BacktestResults} />
        </Switch>
      </Content>
    </AppLayout>
  )
}

export default App
