import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 120000,
})

// ========== 商品归类 ==========

export interface ClassificationRequest {
  goods_name: string
  description?: string
}

export interface ClassificationCandidate {
  hs_code: string
  goods_name: string
  confidence: number
  reason?: string
  elements_summary?: string
}

export interface ClassificationResponse {
  success: boolean
  query: string
  primary_result: ClassificationCandidate | null
  alternatives: ClassificationCandidate[]
  error?: string
}

export const classifyGoods = async (data: ClassificationRequest): Promise<ClassificationResponse> => {
  const resp = await api.post('/classification/classify', data)
  return resp.data
}

// ========== 申报要素 ==========

export interface ElementItem {
  name: string
  example: string | null
  is_required: boolean
  order: number
}

export interface GoodsDetail {
  hs_code: string
  goods_name: string
  declaration_elements: string
  element_count: number
  elements: ElementItem[]
}

export const getGoodsDetail = async (hsCode: string): Promise<GoodsDetail> => {
  const resp = await api.get(`/elements/${hsCode}`)
  return resp.data
}

export const getElementsSummary = async (hsCode: string): Promise<string> => {
  const resp = await api.get(`/elements/${hsCode}/summary`)
  return resp.data.elements_summary
}

// ========== 要素校验 ==========

export interface ValidationRequest {
  hs_code: string
  filled_elements: Record<string, string>
}

export interface MissingElement {
  name: string
  suggestion: string
  example?: string
}

export interface LLMSuggestion {
  element_name: string
  filled_value: string
  is_reasonable: boolean
  advice?: string
}

export interface ElementCheckResult {
  name: string
  value: string
  status: 'ok' | 'warning' | 'error'
  issues: string[]
  suggestions: string[]
}

export interface AIValidation {
  overall_assessment: string
  overall_score: number
  element_analysis: {
    element_name: string
    filled_value: string
    is_reasonable: boolean
    issues: string[]
    suggestions: string[]
  }[]
  improvement_suggestions: string[]
}

export interface ValidationResponse {
  hs_code: string
  goods_name: string
  is_passed: boolean
  overall_score: number
  completeness_score: number
  risk_level: 'low' | 'medium' | 'high'
  missing_elements: MissingElement[]
  suggestions: string[]
  element_check_results: ElementCheckResult[]
  ai_validation: AIValidation
}

export const validateElements = async (data: ValidationRequest): Promise<ValidationResponse> => {
  const resp = await api.post('/validation/check', data)
  return resp.data
}

// ========== 系统 ==========

export interface StatsResponse {
  goods_count: number
  elements_count: number
  status: string
}

export const getStats = async (): Promise<StatsResponse> => {
  const resp = await api.get('/stats')
  return resp.data
}

// ========== 明确商品库 ==========

export interface GoodsItem {
  hs_code: string
  goods_name: string
  declaration_elements: string
  element_count: number
}

export interface GoodsListResponse {
  total: number
  page: number
  page_size: number
  total_pages: number
  items: GoodsItem[]
}

export interface HSChapterStat {
  chapter: string
  count: number
}

export interface DatabaseStats {
  total_goods: number
  total_elements: number
  total_mappings: number
  avg_elements_per_goods: number
  hs_chapters: HSChapterStat[]
}

export interface GoodsListParams {
  page?: number
  pageSize?: number
  keyword?: string
  hsCodePrefix?: string
}

export const getGoodsList = async (params: GoodsListParams): Promise<GoodsListResponse> => {
  const resp = await api.get('/elements', {
    params: {
      page: params.page || 1,
      page_size: params.pageSize || 20,
      keyword: params.keyword || '',
      hs_code_prefix: params.hsCodePrefix || '',
    },
  })
  return resp.data
}

export const getDatabaseStats = async (): Promise<DatabaseStats> => {
  const resp = await api.get('/elements/statistics/overview')
  return resp.data
}
