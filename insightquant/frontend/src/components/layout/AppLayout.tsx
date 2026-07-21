import React from 'react'
import { Layout, Menu } from 'antd'
import { Link, useLocation } from 'react-router-dom'
import {
  DashboardOutlined,
  BarChartOutlined,
  LineChartOutlined,
  SafetyOutlined,
  ExperimentOutlined,
} from '@ant-design/icons'

const { Header, Sider } = Layout

interface AppLayoutProps {
  children: React.ReactNode
}

const AppLayout: React.FC<AppLayoutProps> = ({ children }) => {
  const location = useLocation()

  const menuItems = [
    {
      key: '/',
      icon: <DashboardOutlined />,
      label: <Link to="/">Dashboard</Link>,
    },
    {
      key: '/factors',
      icon: <ExperimentOutlined />,
      label: <Link to="/factors">Factors</Link>,
    },
    {
      key: '/strategies',
      icon: <LineChartOutlined />,
      label: <Link to="/strategies">Strategies</Link>,
    },
    {
      key: '/compliance',
      icon: <SafetyOutlined />,
      label: <Link to="/compliance">Compliance</Link>,
    },
  ]

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header
        style={{
          display: 'flex',
          alignItems: 'center',
          padding: '0 24px',
          background: '#fff',
          borderBottom: '1px solid #f0f0f0',
        }}
      >
        <div style={{ fontSize: '20px', fontWeight: 'bold', marginRight: 'auto' }}>
          InsightQuant
        </div>
        <div style={{ color: '#666', fontSize: '14px' }}>
          Quantitative Research Platform
        </div>
      </Header>
      <Layout>
        <Sider width={200} style={{ background: '#fff' }}>
          <Menu
            mode="inline"
            selectedKeys={[location.pathname]}
            items={menuItems}
            style={{ height: '100%', borderRight: 0 }}
          />
        </Sider>
        <Layout style={{ padding: '0 24px 24px' }}>{children}</Layout>
      </Layout>
    </Layout>
  )
}

export default AppLayout
