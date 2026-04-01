import React from 'react'
import { Row, Col, Card } from 'antd'
import {
  AppstoreOutlined,
  SearchOutlined,
  SafetyCertificateOutlined,
  DatabaseOutlined,
  CheckCircleOutlined,
} from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import { getStats } from '../services/api'

const HomePage: React.FC = () => {
  const navigate = useNavigate()
  const [stats, setStats] = React.useState({ goods_count: 0, elements_count: 0, status: 'loading' })

  React.useEffect(() => {
    getStats().then(setStats).catch(() => setStats(s => ({ ...s, status: 'error' })))
  }, [])

  return (
    <div>
      <h1 className="page-title">首页概览</h1>

      <Row gutter={[24, 24]} style={{ marginBottom: 32 }}>
        <Col span={8}>
          <Card className="stat-card" hoverable>
            <DatabaseOutlined style={{ fontSize: 32, color: '#1677ff', marginBottom: 12 }} />
            <div className="stat-value">{stats.goods_count.toLocaleString()}</div>
            <div className="stat-label">商品编码总数</div>
          </Card>
        </Col>
        <Col span={8}>
          <Card className="stat-card" hoverable>
            <SearchOutlined style={{ fontSize: 32, color: '#722ed1', marginBottom: 12 }} />
            <div className="stat-value">{stats.elements_count.toLocaleString()}</div>
            <div className="stat-label">申报要素种类</div>
          </Card>
        </Col>
        <Col span={8}>
          <Card className="stat-card" hoverable>
            <CheckCircleOutlined
              style={{ fontSize: 32, color: stats.status === 'healthy' ? '#52c41a' : '#ff4d4f', marginBottom: 12 }}
            />
            <div className="stat-value" style={{ color: stats.status === 'healthy' ? '#52c41a' : '#ff4d4f' }}>
              {stats.status === 'healthy' ? '正常' : stats.status === 'loading' ? '检测中...' : '异常'}
            </div>
            <div className="stat-label">系统状态</div>
          </Card>
        </Col>
      </Row>

      <h2 className="section-title">快捷入口</h2>
      <Row gutter={[24, 24]} style={{ marginBottom: 32 }}>
        <Col span={8}>
          <Card className="quick-entry-card" hoverable onClick={() => navigate('/classify')}>
            <AppstoreOutlined className="quick-entry-icon" />
            <div className="quick-entry-title">商品智能归类</div>
            <div className="quick-entry-desc">输入商品名称，AI智能推荐HS编码</div>
          </Card>
        </Col>
        <Col span={8}>
          <Card className="quick-entry-card" hoverable onClick={() => navigate('/elements/query')}>
            <SearchOutlined className="quick-entry-icon" style={{ color: '#722ed1' }} />
            <div className="quick-entry-title">申报要素查询</div>
            <div className="quick-entry-desc">输入HS编码，查看申报要素清单</div>
          </Card>
        </Col>
        <Col span={8}>
          <Card className="quick-entry-card" hoverable onClick={() => navigate('/elements/validation')}>
            <SafetyCertificateOutlined className="quick-entry-icon" style={{ color: '#52c41a' }} />
            <div className="quick-entry-title">申报要素校验</div>
            <div className="quick-entry-desc">AI校验要素完整性，降低申报风险</div>
          </Card>
        </Col>
      </Row>

      <Card>
        <h2 className="section-title">使用指南</h2>
        <ol className="guide-list">
          <li>在「商品归类」页面输入商品名称（如"苹果手机"），系统通过 RAG 检索+重排+LLM推理 推荐最合适的 HS 编码</li>
          <li>在「要素查询」页面输入 HS 编码，查看该商品需要申报的要素清单及填写规范</li>
          <li>在「要素校验」页面填写申报要素后，系统通过 LangGraph 状态机完成完整性与合理性校验</li>
          <li>校验通过后可安全提交单一窗口</li>
        </ol>
      </Card>
    </div>
  )
}

export default HomePage
