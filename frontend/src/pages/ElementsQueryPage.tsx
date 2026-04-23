import React from 'react'
import { Form, Input, Button, Card, Table, message, Spin, Tag, Descriptions } from 'antd'
import { SearchOutlined, CopyOutlined } from '@ant-design/icons'
import { getGoodsDetail, GoodsDetail, ElementItem } from '../services/api'
import { useSearchParams, useNavigate } from 'react-router-dom'

const ElementsQueryPage: React.FC = () => {
  const [loading, setLoading] = React.useState(false)
  const [detail, setDetail] = React.useState<GoodsDetail | null>(null)
  const [form] = Form.useForm()
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()

  React.useEffect(() => {
    const hsCodeParam = searchParams.get('hs_code')
    if (hsCodeParam) {
      form.setFieldsValue({ hs_code: hsCodeParam })
      doQuery(hsCodeParam)
    }
  }, [searchParams.get('hs_code')])

  const doQuery = async (hsCode: string) => {
    setLoading(true)
    setDetail(null)
    try {
      const data = await getGoodsDetail(hsCode)
      setDetail(data)
    } catch (error: unknown) {
      const msg = error instanceof Error ? error.message : '未找到该HS编码'
      message.error(msg)
    } finally {
      setLoading(false)
    }
  }

  const onFinish = (values: { hs_code: string }) => doQuery(values.hs_code)

  const handleCopy = async () => {
    if (!detail) return
    const text = detail.elements?.map((e: ElementItem) => `${e.name}：${e.example || '（需填写）'}`).join('\n') || detail.declaration_elements
    try {
      await navigator.clipboard.writeText(text)
      message.success('已复制到剪贴板')
    } catch {
      message.error('复制失败，请手动复制')
    }
  }

  const columns = [
    { title: '序号', width: 60, render: (_: any, __: any, i: number) => i + 1 },
    { title: '要素名称', dataIndex: 'name', key: 'name', width: 200 },
    {
      title: '是否必填', dataIndex: 'is_required', key: 'is_required', width: 100,
      render: (v: boolean) => v ? <Tag color="red">必填</Tag> : <Tag>选填</Tag>,
    },
    { title: '填写示例', dataIndex: 'example', key: 'example', render: (v: string | null) => v || '-' },
  ]

  return (
    <div>
      <h1 className="page-title">申报要素查询</h1>

      <Card className="form-card">
        <Form form={form} layout="inline" onFinish={onFinish}>
          <Form.Item
            name="hs_code"
            rules={[
              { required: true, message: '请输入HS编码' },
              { pattern: /^\d{10}$/, message: '请输入10位数字编码' },
            ]}
          >
            <Input placeholder="请输入10位HS编码" size="large" style={{ width: 320 }} />
          </Form.Item>
          <Button type="primary" htmlType="submit" size="large" icon={<SearchOutlined />} loading={loading}>
            查询申报要素
          </Button>
        </Form>
      </Card>

      {loading && (
        <Card className="loading-card"><Spin size="large" /><p style={{ marginTop: 16, color: '#8c8c8c' }}>正在查询...</p></Card>
      )}

      {detail && !loading && (
        <>
          <Card className="result-card result-info">
            <Descriptions column={2}>
              <Descriptions.Item label="HS编码"><span className="hs-code-sm">{detail.hs_code}</span></Descriptions.Item>
              <Descriptions.Item label="商品名称"><strong>{detail.goods_name}</strong></Descriptions.Item>
              <Descriptions.Item label="要素数量">{detail.element_count} 项</Descriptions.Item>
              <Descriptions.Item label="操作">
                <Button size="small" icon={<CopyOutlined />} onClick={handleCopy}>复制要素清单</Button>
              </Descriptions.Item>
            </Descriptions>
          </Card>

          {detail.elements?.length > 0 ? (
            <Card className="result-card" title={`申报要素清单（共 ${detail.elements.length} 项）`} style={{ marginTop: 16 }}>
              <Table dataSource={detail.elements} columns={columns} rowKey="name" pagination={false} size="middle" />
            </Card>
          ) : (
            <Card className="result-card" title="申报要素（原始文本）" style={{ marginTop: 16 }}>
              <pre style={{ whiteSpace: 'pre-wrap', lineHeight: 1.8 }}>{detail.declaration_elements}</pre>
            </Card>
          )}

          <div style={{ marginTop: 16, textAlign: 'right' }}>
            <Button type="primary" onClick={() => navigate(`/elements/validation?hs_code=${detail.hs_code}`)}>
              前往校验此HS编码的申报要素
            </Button>
          </div>
        </>
      )}
    </div>
  )
}

export default ElementsQueryPage
