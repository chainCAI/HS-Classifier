import React, { useState, useEffect } from 'react'
import {
  Form, Input, Button, Card, Row, Col, message, Spin, Tag,
  Typography, Space, Progress, Alert, List, Badge, Collapse, Descriptions
} from 'antd'
import {
  SafetyCertificateOutlined,
  CheckCircleOutlined,
  WarningOutlined,
  CloseCircleOutlined,
  RobotOutlined,
  FileTextOutlined,
  BulbOutlined
} from '@ant-design/icons'
import { useSearchParams } from 'react-router-dom'
import { validateElements, ValidationResponse, ElementCheckResult } from '../services/api'

const { TextArea } = Input
const { Title, Text, Paragraph } = Typography

const ValidationPage: React.FC = () => {
  const [searchParams] = useSearchParams()
  const [form] = Form.useForm()
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<ValidationResponse | null>(null)
  const [hsCode, setHsCode] = useState('')

  // 从URL参数获取HS编码
  useEffect(() => {
    const code = searchParams.get('hs_code')
    if (code) {
      setHsCode(code)
      form.setFieldValue('hs_code', code)
    }
  }, [searchParams.get('hs_code')])

  const onFinish = async (values: { hs_code: string; elements_text?: string }) => {
    if (!values.hs_code || values.hs_code.length !== 10) {
      message.error('请输入10位HS编码')
      return
    }

    setLoading(true)
    setResult(null)
    try {
      const elements: Record<string, string> = {}
      if (values.elements_text) {
        // 解析 textarea 中的 key:value 格式
        values.elements_text.split('\n').forEach((line: string) => {
          const [key, ...valueParts] = line.split(/[:：]/)
          if (key && valueParts.length > 0) {
            elements[key.trim()] = valueParts.join(':').trim()
          }
        })
      }

      const response = await validateElements({
        hs_code: values.hs_code,
        filled_elements: elements,
      })
      setResult(response)
      setHsCode(values.hs_code)
    } catch (error: unknown) {
      const msg = error instanceof Error ? error.message : '校验服务暂时不可用'
      message.error(msg)
    } finally {
      setLoading(false)
    }
  }

  // 获取风险等级显示
  const getRiskDisplay = (level: string) => {
    switch (level) {
      case 'low':
        return {
          color: 'success',
          icon: <CheckCircleOutlined />,
          text: '低风险',
          desc: '申报要素填写完整且通过AI校验',
        }
      case 'medium':
        return {
          color: 'warning',
          icon: <WarningOutlined />,
          text: '中风险',
          desc: '申报要素基本完整，但有改进空间',
        }
      case 'high':
      default:
        return {
          color: 'error',
          icon: <CloseCircleOutlined />,
          text: '高风险',
          desc: '申报要素缺失较多或填写不合理',
        }
    }
  }

  // 获取分数颜色
  const getScoreColor = (score: number) => {
    if (score >= 85) return '#52c41a'
    if (score >= 60) return '#faad14'
    return '#ff4d4f'
  }

  // 渲染要素检查结果
  const renderElementResult = (elem: ElementCheckResult, index: number) => {
    const isOk = elem.status === 'ok'
    return (
      <Card
        key={index}
        size="small"
        style={{
          marginBottom: 12,
          borderLeft: `4px solid ${isOk ? '#52c41a' : '#faad14'}`,
        }}
      >
        <Row gutter={16}>
          <Col span={6}>
            <Text strong>{elem.name}</Text>
          </Col>
          <Col span={10}>
            <Text>{elem.value || '-'}</Text>
          </Col>
          <Col span={8}>
            {isOk ? (
              <Tag icon={<CheckCircleOutlined />} color="success">
                正常
              </Tag>
            ) : (
              <Tag icon={<WarningOutlined />} color="warning">
                需关注
              </Tag>
            )}
          </Col>
        </Row>
        {!isOk && (elem.issues.length > 0 || elem.suggestions.length > 0) && (
          <div style={{ marginTop: 12, padding: 12, background: '#fffbe6', borderRadius: 4 }}>
            {elem.issues.length > 0 && (
              <>
                <Text type="danger" strong>
                  <CloseCircleOutlined style={{ marginRight: 4 }} />
                  问题：
                </Text>
                <ul style={{ margin: '4px 0', paddingLeft: 20 }}>
                  {elem.issues.map((issue, i) => (
                    <li key={i}><Text type="danger">{issue}</Text></li>
                  ))}
                </ul>
              </>
            )}
            {elem.suggestions.length > 0 && (
              <>
                <Text type="warning" strong>
                  <BulbOutlined style={{ marginRight: 4 }} />
                  建议：
                </Text>
                <ul style={{ margin: '4px 0', paddingLeft: 20 }}>
                  {elem.suggestions.map((s, i) => (
                    <li key={i}><Text>{s}</Text></li>
                  ))}
                </ul>
              </>
            )}
          </div>
        )}
      </Card>
    )
  }

  return (
    <div>
      <h1 className="page-title">智能要素校验</h1>
      <p className="page-desc">
        基于 LangGraph 状态机工作流：完整性检查 → AI智能分析 → 综合评估
      </p>

      <Row gutter={24}>
        <Col xs={24} lg={8}>
          <Card title="填写申报要素" style={{ borderRadius: 8 }}>
            <Form form={form} layout="vertical" onFinish={onFinish}>
              <Form.Item
                name="hs_code"
                label="HS编码"
                rules={[
                { required: true, message: '请输入HS编码' },
                { pattern: /^\d{10}$/, message: '请输入10位数字编码' },
              ]}
              >
                <Input
                  placeholder="10位HS编码，如：8517130000"
                  maxLength={10}
                  style={{ fontFamily: 'monospace' }}
                />
              </Form.Item>

              <Form.Item
                name="elements_text"
                label="申报要素"
                help="每行一个，格式：要素名: 填写值"
              >
                <TextArea
                  rows={8}
                  placeholder={`用途: 通讯\n品牌: Apple\n型号: iPhone 15\n是否加密: 是`}
                  style={{ fontSize: 14 }}
                />
              </Form.Item>

              <Button
                type="primary"
                htmlType="submit"
                block
                icon={<SafetyCertificateOutlined />}
                loading={loading}
                size="large"
              >
                AI智能校验
              </Button>
            </Form>
          </Card>
        </Col>

        <Col xs={24} lg={16}>
          {loading && (
            <Card style={{ textAlign: 'center', padding: 48 }}>
              <Spin size="large" />
              <Paragraph style={{ marginTop: 24, color: '#8c8c8c' }}>
                LangGraph 状态机执行中...<br />
                1. RETRIEVE 获取要素要求 → 2. COMPLETENESS 完整性检查 →<br />
                3. AI_VALIDATION 智能分析 → 4. REPORT 生成报告
              </Paragraph>
            </Card>
          )}

          {result && !loading && (
            <>
              {/* 总体评估 */}
              <Card style={{ marginBottom: 24, borderRadius: 8 }}>
                <Row gutter={24} align="middle">
                  <Col span={8} style={{ textAlign: 'center' }}>
                    <Progress
                      type="circle"
                      percent={result.overall_score}
                      strokeColor={getScoreColor(result.overall_score)}
                      width={120}
                      format={(p) => <span style={{ fontSize: 28, fontWeight: 'bold' }}>{p}</span>}
                    />
                    <div style={{ marginTop: 12 }}>
                      <Text strong style={{ fontSize: 16 }}>综合评分</Text>
                    </div>
                  </Col>
                  <Col span={16}>
                    {(() => {
                      const risk = getRiskDisplay(result.risk_level)
                      return (
                        <>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
                            <Badge
                              status={result.risk_level === 'low' ? 'success' : result.risk_level === 'medium' ? 'warning' : 'error'}
                              text={null}
                            />
                            <Title level={4} style={{ margin: 0 }}>
                              {risk.icon} {risk.text}
                            </Title>
                          </div>
                          <Paragraph type="secondary">{risk.desc}</Paragraph>

                          <Descriptions size="small" column={2} style={{ marginTop: 16 }}>
                            <Descriptions.Item label="HS编码">
                              <Text code style={{ fontSize: 14 }}>{result.hs_code}</Text>
                            </Descriptions.Item>
                            <Descriptions.Item label="商品名称">
                              {result.goods_name}
                            </Descriptions.Item>
                            <Descriptions.Item label="完整性得分">
                              {Math.round(result.completeness_score * 100)}%
                            </Descriptions.Item>
                            <Descriptions.Item label="AI校验得分">
                              {result.ai_validation?.overall_score || '-'}
                            </Descriptions.Item>
                          </Descriptions>
                        </>
                      )
                    })()}
                  </Col>
                </Row>
              </Card>

              {/* AI智能分析 */}
              {result.ai_validation?.overall_assessment && (
                <Card
                  title={<><RobotOutlined /> AI智能分析</>}
                  style={{ marginBottom: 24, borderRadius: 8 }}
                >
                  <Alert
                    message={result.ai_validation.overall_assessment}
                    type={result.ai_validation.overall_score >= 70 ? 'success' : 'warning'}
                    showIcon
                    style={{ marginBottom: 16 }}
                  />

                  {result.element_check_results.length > 0 && (
                    <Collapse defaultActiveKey={['1']} items={[{
                        key: '1',
                        label: '要素级详细分析',
                        children: result.element_check_results.map((elem, idx) => renderElementResult(elem, idx)),
                      }]} />
                  )}
                </Card>
              )}

              {/* 缺失要素 */}
              {result.missing_elements.length > 0 && (
                <Card
                  title={<><CloseCircleOutlined style={{ color: '#ff4d4f' }} /> 缺失要素</>}
                  style={{ marginBottom: 24, borderRadius: 8 }}
                >
                  <List
                    dataSource={result.missing_elements}
                    renderItem={(item) => (
                      <List.Item>
                        <List.Item.Meta
                          title={<Text type="danger" strong>{item.name}</Text>}
                          description={item.suggestion}
                        />
                      </List.Item>
                    )}
                  />
                </Card>
              )}

              {/* 综合建议 */}
              <Card
                title={<><BulbOutlined /> 综合建议</>}
                style={{ borderRadius: 8 }}
              >
                <List
                  dataSource={result.suggestions}
                  renderItem={(item) => (
                    <List.Item style={{ padding: '8px 0' }}>
                      {item.startsWith('✓') ? (
                        <Text style={{ color: '#52c41a' }}>{item}</Text>
                      ) : item.startsWith('  ') || item.startsWith('•') ? (
                        <Text style={{ paddingLeft: 20 }}>{item.trim()}</Text>
                      ) : (
                        <Text strong>{item}</Text>
                      )}
                    </List.Item>
                  )}
                />
              </Card>
            </>
          )}

          {!result && !loading && (
            <Card style={{ textAlign: 'center', padding: 48, borderRadius: 8 }}>
              <SafetyCertificateOutlined style={{ fontSize: 64, color: '#d9d9d9' }} />
              <Title level={4} style={{ marginTop: 24, color: '#999' }}>
                请输入HS编码和申报要素开始校验
              </Title>
              <Paragraph type="secondary">
                AI将分析您填写的申报要素是否完整、合理<br />
                并给出具体的改进建议
              </Paragraph>
            </Card>
          )}
        </Col>
      </Row>
    </div>
  )
}

export default ValidationPage
