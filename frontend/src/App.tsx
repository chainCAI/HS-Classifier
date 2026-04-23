import React from 'react'
import { BrowserRouter, Routes, Route, Navigate, useNavigate, useLocation } from 'react-router-dom'
import { Layout, Menu, Button, Result } from 'antd'
import {
  HomeOutlined,
  AppstoreOutlined,
  FileTextOutlined,
  SafetyCertificateOutlined,
  QuestionCircleOutlined,
  DatabaseOutlined,
} from '@ant-design/icons'

import HomePage from './pages/HomePage'
import ClassificationPage from './pages/ClassificationPage'
import ElementsQueryPage from './pages/ElementsQueryPage'
import ValidationPage from './pages/ValidationPage'
import HelpPage from './pages/HelpPage'
import DatabasePage from './pages/DatabasePage'

const { Header, Sider, Content } = Layout

// Error Boundary 组件
class ErrorBoundary extends React.Component<{ children: React.ReactNode }, { hasError: boolean }> {
  state = { hasError: false }

  static getDerivedStateFromError() {
    return { hasError: true }
  }

  render() {
    if (this.state.hasError) {
      return (
        <Result
          status="error"
          title="页面渲染出错"
          subTitle="请刷新页面重试"
          extra={<Button type="primary" onClick={() => window.location.reload()}>刷新页面</Button>}
        />
      )
    }
    return this.props.children
  }
}

const menuItems = [
  { key: '/', icon: <HomeOutlined />, label: '首页' },
  { key: '/classify', icon: <AppstoreOutlined />, label: '智能商品归类' },
  { key: '/elements/validation', icon: <SafetyCertificateOutlined />, label: '智能要素校验' },
  { key: '/database', icon: <DatabaseOutlined />, label: '明确商品数据' },
  { key: '/elements/query', icon: <FileTextOutlined />, label: '申报要素查看' },
  { key: '/help', icon: <QuestionCircleOutlined />, label: '帮助中心' },
]

const AppLayout: React.FC = () => {
  const [collapsed, setCollapsed] = React.useState(false)
  const navigate = useNavigate()
  const location = useLocation()

  // 计算当前选中的 key
  const selectedKeys = [location.pathname]

  return (
    <Layout className="app-layout">
      <Header className="app-header">
        <div className="header-title">海关商品智能归类系统</div>
        <div className="header-subtitle">HS Classifier v2.0</div>
      </Header>
      <Layout>
        <Sider
          collapsible
          collapsed={collapsed}
          onCollapse={setCollapsed}
          className="app-sider"
          width={200}
        >
          <Menu
            mode="inline"
            selectedKeys={selectedKeys}
            items={menuItems}
            onClick={({ key }) => {
              if (key.startsWith('/')) navigate(key)
            }}
            className="app-menu"
          />
        </Sider>
        <Content className="main-content">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/classify" element={<ClassificationPage />} />
            <Route path="/database" element={<DatabasePage />} />
            <Route path="/elements/query" element={<ElementsQueryPage />} />
            <Route path="/elements/validation" element={<ValidationPage />} />
            <Route path="/help" element={<HelpPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  )
}

const App: React.FC = () => (
  <BrowserRouter>
    <ErrorBoundary>
      <AppLayout />
    </ErrorBoundary>
  </BrowserRouter>
)

export default App
