import React, { useState } from 'react'
import {
  Form, Input, Button, Card, Row, Col, message, Spin, Modal, Tag,
  Typography, Space, Divider, Badge
} from 'antd'
import {
  SearchOutlined,
  CheckCircleOutlined,
  ArrowRightOutlined,
  BulbOutlined,
  FileTextOutlined,
  SafetyCertificateOutlined,
  CrownOutlined
} from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import { classifyGoods, ClassificationResponse, ClassificationCandidate } from '../services/api'

const { TextArea } = Input
const { Title, Text, Paragraph } = Typography

const ClassificationPage: React.FC = () => {
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<ClassificationResponse | null>(null)
  const [modalVisible, setModalVisible] = useState(false)
  const [form] = Form.useForm()
  const navigate = useNavigate()

  const onFinish = async (values: { goods_name: string; description?: string }) => {
    setLoading(true)
    try {
      const response = await classifyGoods({
        goods_name: values.goods_name,
        description: values.description,
      })
      if (response.success) {
        setResult(response)
        setModalVisible(true)
      } else {
        message.error(response.error || '归类失败')
      }
    } catch (error: unknown) {
      const msg = error instanceof Error ? error.message : '归类服务暂时不可用'
      message.error(msg)
    } finally {
      setLoading(false)
    }
  }

  // 获取置信度颜色
  const getConfidenceColor = (score: number) => {
    if (score >= 85) return '#52c41a'
    if (score >= 70) return '#1890ff'
    if (score >= 50) return '#faad14'
    return '#ff4d4f'
  }

  // 获取置信度标签
  const getConfidenceLabel = (score: number) => {
    if (score >= 85) return '高置信度'
    if (score >= 70) return '较高置信度'
    if (score >= 50) return '中等置信度'
    return '低置信度'
  }

  // 渲染单个结果卡片
  const renderResultCard = (
    candidate: ClassificationCandidate,
    index: number,
    isPrimary: boolean = false
  ) => {
    const color = getConfidenceColor(candidate.confidence)

    // 最佳推荐使用带 Ribbons 的卡片
    if (isPrimary) {
      return (
        <Badge.Ribbon text="最佳推荐" color={color} placement="start">
          <Card
            key={candidate.hs_code}
            style={{
              marginBottom: 16,
              border: `2px solid ${color}`,
              borderRadius: 8,
              background: '#f6ffed',
              marginTop: 16,
            }}
          >
            <Row gutter={24} align="middle">
              <Col span={12}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 8 }}>
                  <Title level={3} style={{ margin: 0, color, fontFamily: 'monospace' }}>
                    {candidate.hs_code}
                  </Title>
                  <CrownOutlined style={{ fontSize: 24, color }} />
                </div>
                <Text strong style={{ fontSize: 16 }}>{candidate.goods_name}</Text>
              </Col>

              <Col span={6}>
                <div style={{ textAlign: 'center' }}>
                  <div style={{ fontSize: 32, fontWeight: 'bold', color }}>
                    {candidate.confidence}%
                  </div>
                  <Tag color={color === '#52c41a' ? 'success' : color === '#1890ff' ? 'processing' : color === '#faad14' ? 'warning' : 'error'}>
                    {getConfidenceLabel(candidate.confidence)}
                  </Tag>
                </div>
              </Col>

              <Col span={6}>
                <Space direction="vertical" style={{ width: '100%' }}>
                  <Button
                    type="primary"
                    icon={<FileTextOutlined />}
                    block
                    onClick={() => {
                      setModalVisible(false)
                      navigate(`/elements/query?hs_code=${candidate.hs_code}`)
                    }}
                  >
                    查看申报要素
                  </Button>
                  <Button
                    icon={<SafetyCertificateOutlined />}
                    block
                    onClick={() => {
                      setModalVisible(false)
                      navigate(`/elements/validation?hs_code=${candidate.hs_code}`)
                    }}
                  >
                    校验申报要素
                  </Button>
                </Space>
              </Col>
            </Row>

            {candidate.reason && (
              <>
                <Divider style={{ margin: '16px 0' }} />
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
                  <BulbOutlined style={{ color: '#faad14', fontSize: 16, marginTop: 4 }} />
                  <div>
                    <Text type="secondary">归类理由：</Text>
                    <Paragraph style={{ margin: '4px 0 0 0', color: '#595959' }}>
                      {candidate.reason}
                    </Paragraph>
                  </div>
                </div>
              </>
            )}

            {candidate.elements_summary && (
              <>
                <Divider style={{ margin: '16px 0' }} />
                <div>
                  <Text type="secondary">申报要素：</Text>
                  <div style={{ marginTop: 8 }}>
                    {(() => {
                      const parts = candidate.elements_summary!.split('、')
                      return <>
                        {parts.slice(0, 6).map((e, i) => (
                          <Tag key={i} style={{ marginBottom: 4 }}>{e}</Tag>
                        ))}
                        {parts.length > 6 && <Tag>...</Tag>}
                      </>
                    })()}
                  </div>
                </div>
              </>
            )}
          </Card>
        </Badge.Ribbon>
      )
    }

    // 备选结果普通卡片
    return (
      <Card
        key={candidate.hs_code}
        style={{
          marginBottom: 16,
          border: '1px solid #d9d9d9',
          borderRadius: 8,
          background: '#fff',
        }}
      >
        <Row gutter={24} align="middle">
          <Col span={2}>
            <div style={{ textAlign: 'center' }}>
              <Text type="secondary" style={{ fontSize: 20, fontWeight: 'bold' }}>
                #{index + 1}
              </Text>
            </div>
          </Col>

          <Col span={8}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 8 }}>
              <Title level={3} style={{ margin: 0, color, fontFamily: 'monospace' }}>
                {candidate.hs_code}
              </Title>
            </div>
            <Text strong style={{ fontSize: 16 }}>{candidate.goods_name}</Text>
          </Col>

          <Col span={6}>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: 32, fontWeight: 'bold', color }}>
                {candidate.confidence}%
              </div>
              <Tag color={color === '#52c41a' ? 'success' : color === '#1890ff' ? 'processing' : color === '#faad14' ? 'warning' : 'error'}>
                {getConfidenceLabel(candidate.confidence)}
              </Tag>
            </div>
          </Col>

          <Col span={8}>
            <Space direction="vertical" style={{ width: '100%' }}>
              <Button
                icon={<FileTextOutlined />}
                block
                onClick={() => {
                  setModalVisible(false)
                  navigate(`/elements/query?hs_code=${candidate.hs_code}`)
                }}
              >
                查看申报要素
              </Button>
              <Button
                icon={<SafetyCertificateOutlined />}
                block
                onClick={() => {
                  setModalVisible(false)
                  navigate(`/elements/validation?hs_code=${candidate.hs_code}`)
                }}
              >
                校验申报要素
              </Button>
            </Space>
          </Col>
        </Row>

        {candidate.reason && (
          <>
            <Divider style={{ margin: '16px 0' }} />
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
              <BulbOutlined style={{ color: '#faad14', fontSize: 16, marginTop: 4 }} />
              <div>
                <Text type="secondary">归类理由：</Text>
                <Paragraph style={{ margin: '4px 0 0 0', color: '#595959' }}>
                  {candidate.reason}
                </Paragraph>
              </div>
            </div>
          </>
        )}

        {candidate.elements_summary && (
          <>
            <Divider style={{ margin: '16px 0' }} />
            <div>
              <Text type="secondary">申报要素：</Text>
              <div style={{ marginTop: 8 }}>
                {(() => {
                  const parts = candidate.elements_summary!.split('、')
                  return <>
                    {parts.slice(0, 6).map((e, i) => (
                      <Tag key={i} style={{ marginBottom: 4 }}>{e}</Tag>
                    ))}
                    {parts.length > 6 && <Tag>...</Tag>}
                  </>
                })()}
              </div>
            </div>
          </>
        )}
      </Card>
    )
  }

  return (
    <div>
      <h1 className="page-title">智能商品归类</h1>
      <p className="page-desc">
        基于 RAG (Retrieve → Rerank → Generate) 技术，智能分析商品信息并推荐最匹配的 HS 编码
      </p>

      <Row justify="center">
        <Col xs={24} md={20} lg={16}>
          <Card className="form-card" style={{ borderRadius: 12, boxShadow: '0 4px 12px rgba(0,0,0,0.08)' }}>
            <Form form={form} layout="vertical" onFinish={onFinish}>
              <Form.Item
                name="goods_name"
                label={<Text strong style={{ fontSize: 16 }}>商品名称</Text>}
                rules={[{ required: true, message: '请输入商品名称' }]}
              >
                <Input
                  placeholder="请输入商品名称，例如：苹果手机、不锈钢餐具、蓝牙耳机..."
                  size="large"
                  style={{ height: 48, fontSize: 16 }}
                />
              </Form.Item>

              <Form.Item
                name="description"
                label={
                  <Space>
                    <Text strong style={{ fontSize: 16 }}>商品描述</Text>
                    <Tag color="default">选填</Tag>
                  </Space>
                }
              >
                <TextArea
                  placeholder="补充描述有助于更准确归类，例如：外壳是塑料和金属材质，主要用于无线通讯..."
                  rows={4}
                  style={{ fontSize: 15 }}
                />
              </Form.Item>

              <div style={{ textAlign: 'center', marginTop: 24 }}>
                <Button
                  type="primary"
                  htmlType="submit"
                  size="large"
                  icon={<SearchOutlined />}
                  loading={loading}
                  style={{
                    height: 48,
                    fontSize: 18,
                    padding: '0 48px',
                    borderRadius: 24,
                  }}
                >
                  智能推荐 HS 编码
                </Button>
              </div>
            </Form>
          </Card>
        </Col>
      </Row>

      {/* 加载状态 */}
      {loading && (
        <Card style={{ marginTop: 24, textAlign: 'center', padding: 48 }}>
          <Spin size="large" tip="AI 正在分析中..."><div style={{ minHeight: 80 }} /></Spin>
          <Paragraph style={{ marginTop: 24, color: '#8c8c8c' }}>
            正在执行智能分析流程：<br />
            1. Embedding 向量化 → 2. 向量库检索 → 3. 语义重排序 → 4. LLM 智能推理
          </Paragraph>
        </Card>
      )}

      {/* 结果弹窗 */}
      <Modal
        title={
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <CheckCircleOutlined style={{ color: '#52c41a', fontSize: 24 }} />
            <span>智能归类结果</span>
          </div>
        }
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        width={900}
        footer={[
          <Button key="close" onClick={() => setModalVisible(false)}>
            关闭
          </Button>,
          <Button
            key="again"
            type="primary"
            onClick={() => {
              setModalVisible(false)
              form.resetFields()
            }}
          >
            再次归类
          </Button>,
        ]}
      >
        {result && (
          <div style={{ maxHeight: 600, overflowY: 'auto', padding: '0 8px' }}>
            <Text type="secondary" style={{ display: 'block', marginBottom: 16 }}>
              查询：「{result.query}」共找到 {1 + (result.alternatives?.length || 0)} 个推荐结果
            </Text>

            {/* 最佳推荐 */}
            {result.primary_result && renderResultCard(result.primary_result, 0, true)}

            {/* 备选结果 */}
            {result.alternatives && result.alternatives.length > 0 && (
              <>
                <Divider orientation="left">备选方案</Divider>
                {result.alternatives.map((alt, index) =>
                  renderResultCard(alt, index + 1, false)
                )}
              </>
            )}

            <div style={{ marginTop: 24, padding: 16, background: '#f5f5f5', borderRadius: 8 }}>
              <Text type="secondary" style={{ fontSize: 13 }}>
                <ArrowRightOutlined style={{ marginRight: 8 }} />
                提示：推荐结果基于向量相似度和AI推理，最终归类请以海关审核为准。
                建议您查看申报要素并进行校验后再提交申报。
              </Text>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}

export default ClassificationPage
