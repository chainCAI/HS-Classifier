import React, { useState, useEffect } from 'react'
import { Card, Table, Input, Statistic, Row, Col, Tag, Space, Pagination, Spin, Alert, Button, message } from 'antd'
import {
  DatabaseOutlined,
  FileTextOutlined,
  TagsOutlined,
  PieChartOutlined,
  SearchOutlined,
  ReloadOutlined,
} from '@ant-design/icons'
import { getGoodsList, getDatabaseStats, GoodsItem, DatabaseStats } from '../services/api'

const DatabasePage: React.FC = () => {
  // 状态
  const [loading, setLoading] = useState(false)
  const [statsLoading, setStatsLoading] = useState(false)
  const [goodsList, setGoodsList] = useState<GoodsItem[]>([])
  const [stats, setStats] = useState<DatabaseStats | null>(null)
  const [pagination, setPagination] = useState({
    current: 1,
    pageSize: 20,
    total: 0,
    totalPages: 0,
  })
  const [searchParams, setSearchParams] = useState({
    keyword: '',
    hsCodePrefix: '',
  })

  // 加载统计数据
  const loadStats = async () => {
    setStatsLoading(true)
    try {
      const data = await getDatabaseStats()
      setStats(data)
    } catch (error) {
      console.error('加载统计数据失败:', error)
      message.error('统计数据加载失败')
    } finally {
      setStatsLoading(false)
    }
  }

  // 加载商品列表
  const loadGoods = async (page = 1, pageSize = 20, keywordOverride?: string, prefixOverride?: string) => {
    setLoading(true)
    try {
      const result = await getGoodsList({
        page,
        pageSize,
        keyword: keywordOverride ?? searchParams.keyword,
        hsCodePrefix: prefixOverride ?? searchParams.hsCodePrefix,
      })
      setGoodsList(result.items)
      setPagination({
        current: result.page,
        pageSize: result.page_size,
        total: result.total,
        totalPages: result.total_pages,
      })
    } catch (error) {
      console.error('加载商品列表失败:', error)
      message.error('商品列表加载失败')
    } finally {
      setLoading(false)
    }
  }

  // 初始加载
  useEffect(() => {
    loadStats()
    loadGoods(1, 20)
  }, [])

  // 搜索
  const handleSearch = () => {
    loadGoods(1, pagination.pageSize)
  }

  // 分页变化
  const handlePageChange = (page: number, pageSize?: number) => {
    loadGoods(page, pageSize || pagination.pageSize)
  }

  // 表格列定义
  const columns = [
    {
      title: 'HS编码',
      dataIndex: 'hs_code',
      key: 'hs_code',
      width: 120,
      render: (text: string) => (
        <Tag color="blue" style={{ fontFamily: 'monospace', fontSize: '14px' }}>
          {text}
        </Tag>
      ),
    },
    {
      title: '商品名称',
      dataIndex: 'goods_name',
      key: 'goods_name',
      ellipsis: true,
      render: (text: string) => (
        <span style={{ fontWeight: 500 }}>{text}</span>
      ),
    },
    {
      title: '申报要素数量',
      dataIndex: 'element_count',
      key: 'element_count',
      width: 120,
      align: 'center' as const,
      render: (count: number) => (
        <Tag color={count > 5 ? 'orange' : 'green'}>{count} 项</Tag>
      ),
    },
    {
      title: '申报要素',
      dataIndex: 'declaration_elements',
      key: 'declaration_elements',
      ellipsis: true,
      render: (text: string) => (
        <span style={{ color: '#666', fontSize: '13px' }}>{text}</span>
      ),
    },
  ]

  // 获取HS编码章节颜色
  const getChapterColor = (chapter: string): string => {
    const colors: Record<string, string> = {
      '01': 'red', '02': 'volcano', '03': 'orange', '04': 'gold',
      '05': 'yellow', '06': 'lime', '07': 'green', '08': 'cyan',
      '09': 'blue', '10': 'geekblue', '11': 'purple', '12': 'magenta',
    }
    return colors[chapter] || 'default'
  }

  return (
    <div className="database-page">
      {/* 页面标题 */}
      <div style={{ marginBottom: 24 }}>
        <h2 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: 12 }}>
          <DatabaseOutlined style={{ color: '#1890ff' }} />
          明确商品编码库
        </h2>
        <p style={{ margin: '8px 0 0 0', color: '#666' }}>
          查询系统中已导入的海关商品编码数据，共收录 {stats?.total_goods.toLocaleString() || '-'} 条商品记录
        </p>
      </div>

      {/* 统计卡片 */}
      <Spin spinning={statsLoading}>
        <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
          <Col xs={24} sm={12} lg={6}>
            <Card bordered={false} style={{ background: '#e6f7ff', borderRadius: 8 }}>
              <Statistic
                title="商品总数"
                value={stats?.total_goods || 0}
                prefix={<DatabaseOutlined />}
                valueStyle={{ color: '#1890ff', fontWeight: 'bold' }}
              />
              <div style={{ marginTop: 8, fontSize: '12px', color: '#666' }}>
                10位HS编码商品
              </div>
            </Card>
          </Col>
          <Col xs={24} sm={12} lg={6}>
            <Card bordered={false} style={{ background: '#f6ffed', borderRadius: 8 }}>
              <Statistic
                title="要素种类"
                value={stats?.total_elements || 0}
                prefix={<TagsOutlined />}
                valueStyle={{ color: '#52c41a', fontWeight: 'bold' }}
              />
              <div style={{ marginTop: 8, fontSize: '12px', color: '#666' }}>
                去重后的申报要素
              </div>
            </Card>
          </Col>
          <Col xs={24} sm={12} lg={6}>
            <Card bordered={false} style={{ background: '#fff7e6', borderRadius: 8 }}>
              <Statistic
                title="要素映射"
                value={stats?.total_mappings || 0}
                prefix={<FileTextOutlined />}
                valueStyle={{ color: '#fa8c16', fontWeight: 'bold' }}
              />
              <div style={{ marginTop: 8, fontSize: '12px', color: '#666' }}>
                HS-要素关联关系
              </div>
            </Card>
          </Col>
          <Col xs={24} sm={12} lg={6}>
            <Card bordered={false} style={{ background: '#f9f0ff', borderRadius: 8 }}>
              <Statistic
                title="平均要素数"
                value={stats?.avg_elements_per_goods || 0}
                prefix={<PieChartOutlined />}
                valueStyle={{ color: '#722ed1', fontWeight: 'bold' }}
                suffix="项"
              />
              <div style={{ marginTop: 8, fontSize: '12px', color: '#666' }}>
                每商品平均要素
              </div>
            </Card>
          </Col>
        </Row>
      </Spin>

      {/* 章节分布 */}
      {stats && stats.hs_chapters.length > 0 && (
        <Card
          title="HS编码章节分布（前10章）"
          bordered={false}
          style={{ marginBottom: 24, borderRadius: 8 }}
        >
          <Space wrap size={[12, 12]}>
            {stats.hs_chapters.map((item) => (
              <Tag
                key={item.chapter}
                color={getChapterColor(item.chapter)}
                style={{ padding: '4px 12px', fontSize: '14px' }}
              >
                第{item.chapter}章: {item.count.toLocaleString()}条
              </Tag>
            ))}
          </Space>
        </Card>
      )}

      {/* 搜索区域 */}
      <Card
        title="商品查询"
        bordered={false}
        style={{ marginBottom: 24, borderRadius: 8 }}
      >
        <Space wrap size={[16, 16]} style={{ width: '100%' }}>
          <Input
            placeholder="搜索商品名称或申报要素"
            prefix={<SearchOutlined />}
            value={searchParams.keyword}
            onChange={(e) => setSearchParams({ ...searchParams, keyword: e.target.value })}
            onPressEnter={handleSearch}
            style={{ width: 300 }}
            allowClear
          />
          <Input
            placeholder="HS编码前缀筛选"
            prefix={<span style={{ color: '#999' }}>HS</span>}
            value={searchParams.hsCodePrefix}
            onChange={(e) => setSearchParams({ ...searchParams, hsCodePrefix: e.target.value })}
            onPressEnter={handleSearch}
            style={{ width: 180 }}
            maxLength={4}
            allowClear
          />
          <Button
            type="primary"
            icon={<SearchOutlined />}
            onClick={handleSearch}
            size="middle"
          >
            查询
          </Button>
          <Button
            icon={<ReloadOutlined />}
            onClick={() => {
              setSearchParams({ keyword: '', hsCodePrefix: '' })
              loadGoods(1, pagination.pageSize, '', '')
            }}
            size="middle"
          >
            重置
          </Button>
        </Space>
      </Card>

      {/* 数据表格 */}
      <Card bordered={false} style={{ borderRadius: 8 }}>
        <Alert
          message={`共找到 ${pagination.total.toLocaleString()} 条记录，每页显示 ${pagination.pageSize} 条`}
          type="info"
          showIcon
          style={{ marginBottom: 16 }}
        />
        <Table
          columns={columns}
          dataSource={goodsList}
          rowKey="hs_code"
          loading={loading}
          pagination={false}
          scroll={{ x: 800 }}
          size="middle"
        />
        <div style={{ marginTop: 24, display: 'flex', justifyContent: 'flex-end' }}>
          <Pagination
            current={pagination.current}
            pageSize={pagination.pageSize}
            total={pagination.total}
            showSizeChanger
            showQuickJumper
            showTotal={(total) => `共 ${total.toLocaleString()} 条`}
            onChange={handlePageChange}
            onShowSizeChange={handlePageChange}
            pageSizeOptions={['10', '20', '50', '100']}
          />
        </div>
      </Card>
    </div>
  )
}

export default DatabasePage
