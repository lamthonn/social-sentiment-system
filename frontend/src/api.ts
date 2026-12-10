/** Client gọi FastAPI backend.
 *
 * Dev: Vite proxy `/api` -> http://localhost:8000 (xem vite.config.ts),
 * nên không cần cấu hình CORS phức tạp khi phát triển local.
 * Prod: đổi VITE_API_BASE_URL (file .env) trỏ thẳng tới domain API.
 */
const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api'

// Token đăng nhập lưu trong sessionStorage (mất khi đóng tab) - mọi request đều gửi kèm.
const TOKEN_KEY = 'sss-token'
export const auth = {
  get token(): string | null {
    try { return sessionStorage.getItem(TOKEN_KEY) } catch { return null }
  },
  set(token: string | null) {
    try {
      if (token) sessionStorage.setItem(TOKEN_KEY, token)
      else sessionStorage.removeItem(TOKEN_KEY)
    } catch { /* trình duyệt chặn storage */ }
  },
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = { ...(init?.headers as Record<string, string>) }
  if (init?.body) headers['Content-Type'] = 'application/json'
  if (auth.token) headers.Authorization = `Bearer ${auth.token}`
  const res = await fetch(`${BASE_URL}${path}`, { ...init, headers })
  if (!res.ok) {
    let detail = ''
    try {
      const body = await res.json()
      detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail ?? body)
    } catch { /* không phải JSON */ }
    if (res.status === 401 && path !== '/auth/login') {
      auth.set(null)
      window.dispatchEvent(new Event('sss-logout')) // App bắt sự kiện này để quay về màn đăng nhập
    }
    throw new ApiError(res.status, detail || `API ${path} trả về ${res.status}`)
  }
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}

const qs = (params: Record<string, string | number | boolean | undefined | null>) => {
  const q = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => { if (v !== undefined && v !== null && v !== '') q.set(k, String(v)) })
  return q.toString()
}

/** Bộ dữ liệu: train = menu 1 (tạo model), predict = menu 2 (dự đoán). Xem storage/datasets.py. */
export type Dataset = 'train' | 'predict'

export interface HealthResponse {
  status: string
}

export interface StatsResponse {
  total_posts: number
  analyzed: number
}

export interface RawPost {
  id: number
  platform: string
  post_id: string
  author_hash: string
  content: string
  category: string | null
  posted_at: string | null
  collected_at: string
}

export interface PostListResponse {
  items: RawPost[]
  total: number
  page: number
  page_size: number
}

export interface ListPostsParams {
  page?: number
  pageSize?: number
  platform?: string
  category?: string
}

export interface SearchQuery {
  id: number
  platform: string
  query: string
  max_videos: number
  published_within_days: number
  enabled: boolean
  created_at: string
  dataset?: Dataset
}

export type SearchQueryInput = Omit<SearchQuery, 'id' | 'created_at'>

export interface TrackedVideo {
  id: number
  platform: string
  video_id: string
  label: string | null
  enabled: boolean
  created_at: string
  dataset?: Dataset
}

export type TrackedVideoInput = Omit<TrackedVideo, 'id' | 'created_at'>

export interface TrackedChannel {
  id: number
  platform: string
  channel_id: string
  label: string | null
  max_videos: number
  enabled: boolean
  created_at: string
  dataset?: Dataset
}

export type TrackedChannelInput = Omit<TrackedChannel, 'id' | 'platform' | 'created_at'>

export interface VideoInfo {
  platform: string
  video_id: string
  title: string
  channel_title: string | null
  published_at: string | null
  view_count: number | null
  like_count: number | null
  comment_count: number | null
  captured_at: string | null
  collected_comments: number
}

export interface VideoList {
  items: VideoInfo[]
  total: number
  page: number
  page_size: number
}

export interface VideoDetail {
  video: VideoInfo
  description: string | null
  tags: string[]
  snapshots: { captured_at: string; view_count: number | null; like_count: number | null; comment_count: number | null }[]
  top_comments: { post_id: string; text: string | null; like_count: number | null; reply_count: number | null; is_reply: boolean }[]
}

export interface CleanPost {
  id: number
  platform: string
  category: string | null
  clean_text: string
  lang: string
  is_spam: boolean
  is_duplicate: boolean
  processed_at: string
}
export interface CleanPostList { items: CleanPost[]; total: number; page: number; page_size: number }

export interface SchedulerStatus {
  enabled: boolean
  poll_interval_minutes: number
  next_run_at: string | null
  dataset?: Dataset
  target_posts?: number | null // số bình luận mục tiêu, job tự tắt khi đạt
  total_posts?: number // số bình luận đang có trong bộ dữ liệu
}

export const api = {
  health: () => request<HealthResponse>('/health'),
  stats: () => request<StatsResponse>('/stats'),
  posts: ({ page = 1, pageSize = 20, platform, category, dataset = 'train' }: ListPostsParams & { dataset?: Dataset } = {}) => {
    const query = new URLSearchParams({ page: String(page), page_size: String(pageSize), dataset })
    if (platform) query.set('platform', platform)
    if (category) query.set('category', category)
    return request<PostListResponse>(`/posts?${query.toString()}`)
  },
  cleanPosts: (p: { page: number; pageSize: number; dataset: Dataset; flag?: string }) =>
    request<CleanPostList>(`/clean-posts?${qs({ page: p.page, page_size: p.pageSize, dataset: p.dataset, flag: p.flag })}`),
  postCategories: (dataset: Dataset = 'train') => request<string[]>(`/posts/categories?dataset=${dataset}`),

  searchQueries: {
    list: (dataset: Dataset = 'train') => request<SearchQuery[]>(`/search-queries?dataset=${dataset}`),
    create: (payload: SearchQueryInput) =>
      request<SearchQuery>('/search-queries', { method: 'POST', body: JSON.stringify(payload) }),
    update: (id: number, payload: SearchQueryInput) =>
      request<SearchQuery>(`/search-queries/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
    remove: (id: number) => request<void>(`/search-queries/${id}`, { method: 'DELETE' }),
  },

  trackedVideos: {
    list: (dataset: Dataset = 'train') => request<TrackedVideo[]>(`/tracked-videos?dataset=${dataset}`),
    create: (payload: TrackedVideoInput) =>
      request<TrackedVideo>('/tracked-videos', { method: 'POST', body: JSON.stringify(payload) }),
    update: (id: number, payload: TrackedVideoInput) =>
      request<TrackedVideo>(`/tracked-videos/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
    remove: (id: number) => request<void>(`/tracked-videos/${id}`, { method: 'DELETE' }),
  },

  trackedChannels: {
    list: (dataset: Dataset = 'train') => request<TrackedChannel[]>(`/tracked-channels?dataset=${dataset}`),
    create: (payload: TrackedChannelInput) =>
      request<TrackedChannel>('/tracked-channels', { method: 'POST', body: JSON.stringify(payload) }),
    update: (id: number, payload: TrackedChannelInput) =>
      request<TrackedChannel>(`/tracked-channels/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
    remove: (id: number) => request<void>(`/tracked-channels/${id}`, { method: 'DELETE' }),
  },

  videos: {
    list: (p: { page: number; pageSize: number; q?: string; sort: string; dataset?: Dataset }) =>
      request<VideoList>(`/videos?${qs({ page: p.page, page_size: p.pageSize, q: p.q, sort: p.sort, dataset: p.dataset ?? 'train' })}`),
    detail: (videoId: string, dataset: Dataset = 'train') => request<VideoDetail>(`/videos/${encodeURIComponent(videoId)}?dataset=${dataset}`),
  },

  scheduler: {
    status: (dataset: Dataset = 'train') => request<SchedulerStatus>(`/scheduler?dataset=${dataset}`),
    // targetPosts: chỉ gửi khi muốn đổi số bình luận mục tiêu (bỏ qua = giữ nguyên)
    toggle: (enabled: boolean, dataset: Dataset = 'train', targetPosts?: number) =>
      request<SchedulerStatus>('/scheduler/toggle', { method: 'POST', body: JSON.stringify({ enabled, dataset, target_posts: targetPosts }) }),
  },

  // ===== webapp quản lý (api/app_routes.py) =====
  login: (username: string, password: string) =>
    request<{ token: string; user: CurrentUser }>('/auth/login', { method: 'POST', body: JSON.stringify({ username, password }) }),
  me: () => request<CurrentUser>('/auth/me'),
  changePassword: (old_password: string, new_password: string) =>
    request<{ ok: boolean }>('/auth/change-password', { method: 'POST', body: JSON.stringify({ old_password, new_password }) }),
  dashboard: (days: number, category?: string) => request<DashboardSummary>(`/dashboard/summary?${qs({ days, category })}`),
  analysisPosts: (p: AnalysisQuery) => request<Paged<AnalysisPost>>(`/analysis/posts?${qs({ ...p })}`),
  topics: (category?: string) => request<TopicsResponse>(`/topics/latest?${qs({ category })}`),
  modelRuns: () => request<ModelRunInfo[]>('/models/runs'),
  experiments: () => request<ExperimentInfo[]>('/experiments'),
  selectModel: (id: number) => request<ModelRunInfo>(`/models/${id}/select`, { method: 'POST' }),
  pipelineRuns: (page: number, step?: string, dataset?: Dataset) => request<PipelineRunsResponse>(`/pipeline/runs?${qs({ page, step, dataset })}`),
  runStep: (body: { step: string; task?: string; model?: string; epochs?: number }) =>
    request<{ started: string }>('/pipeline/run', { method: 'POST', body: JSON.stringify(body) }),
  users: {
    list: () => request<UserInfo[]>('/users'),
    create: (body: { username: string; password: string; role: Role }) =>
      request<UserInfo>('/users', { method: 'POST', body: JSON.stringify(body) }),
    update: (id: number, body: Partial<{ role: Role; is_active: boolean; password: string }>) =>
      request<UserInfo>(`/users/${id}`, { method: 'PUT', body: JSON.stringify(body) }),
  },
  audit: (p: { page: number; username?: string; action?: string; failed_only?: boolean }) =>
    request<Paged<AuditItem>>(`/audit?${qs({ ...p, page_size: 50 })}`),
}

export type Role = 'viewer' | 'analyst' | 'admin'
export const ROLE_LABEL: Record<Role, string> = { viewer: 'Người xem', analyst: 'Phân tích viên', admin: 'Quản trị' }
export interface CurrentUser { username: string; role: Role }
export interface Paged<T> { items: T[]; total: number; page?: number; page_size?: number }

export interface DashboardSummary {
  totals: Record<string, number>
  distribution: { sentiment: Record<string, number>; emotion: Record<string, number> }
  series: { sentiment: { day: string; label: string; count: number }[]; emotion: { day: string; label: string; count: number }[] }
  by_category: { category: string; label: string; count: number }[]
  models: Record<'sentiment' | 'emotion', { run_code: string; model_name: string; f1_macro: number } | null>
  monitor: ({ at: string; alerts?: string[] } & Record<string, unknown>) | null
  categories: string[]
}

export interface AnalysisQuery {
  page: number; page_size: number; q?: string; category?: string; platform?: string; sentiment?: string; emotion?: string; include_spam?: boolean
}
export interface AnalysisPost {
  id: number; platform: string; category: string | null; author_hash: string; posted_at: string | null; collected_at: string
  text: string | null; content: string | null; lang: string | null; is_spam: boolean | null
  sentiment: string | null; sentiment_score: number | null; emotion: string | null; emotion_score: number | null
}

export interface TopicInfo {
  id: number; category: string | null; keywords: string; size: number; trend_label: string; growth: number
  sentiment_shift: string; positive_share: number; negative_share: number; neutral_share: number
  daily: { day: string; count: number; positive: number; negative: number }[]
}
export interface TopicsResponse { run: ({ id: number; finished_at: string } & Record<string, unknown>) | null; topics: TopicInfo[] }

export interface ModelRunInfo {
  id: number; run_code: string; task: 'sentiment' | 'emotion'; model_key: string; model_name: string; dataset: string
  dataset_version: string; params: Record<string, unknown>; accuracy: number; f1_macro: number; precision_macro: number
  recall_macro: number; per_class: Record<string, { precision: number; recall: number; f1: number; support: number }>
  confusion: { labels: string[]; matrix: number[][] }; train_seconds: number; selected: boolean; created_at: string
  // (Nam, T-34/T-29) F1 trên tập MXH chung, cổng kiểm định, artifact đã niêm phong
  f1_social: number | null; sealed: boolean
  validation: { passed: boolean; checks: Record<string, { ok: boolean } & Record<string, unknown>>
    social: { accuracy: number; f1_macro: number; majority_f1: number; n: number; synthetic: boolean
      per_noise: Record<string, { n: number; accuracy: number }> } | null } | null
}

export interface PipelineRunInfo {
  id: number; step: string; status: string; started_at: string; finished_at: string | null; records_in: number
  records_out: number; triggered_by: string; info: Record<string, unknown> | string | null
}
export interface PipelineRunsResponse { total: number; running: string[]; items: PipelineRunInfo[] }

export interface ExperimentInfo {
  name: string; title: string; question: string; description: string; created_at: string
  tables: { title: string; columns: string[]; rows: Record<string, string | number | null>[] }[]
  findings: string[]; env: Record<string, string>
}

export interface UserInfo { id: number; username: string; role: Role; is_active: boolean; created_at: string }
export interface AuditItem { id: number; at: string; username: string | null; action: string; detail: string | null; ip: string | null; success: boolean }

// (Nam, T-34) quản lý phiên bản / chọn mô hình - khai báo bổ sung (gộp interface của TypeScript), không sửa phần trên
export interface ModelRunInfo { version: number | null; selected_by: string | null }
export interface ModelSelectionInfo {
  id: number; task: 'sentiment' | 'emotion'; run_id: number; run_code: string; previous_run_code: string | null
  mode: 'auto' | 'manual'; by: string; reason: string | null; created_at: string
  model_name: string | null; f1_social: number | null; still_valid: boolean
}
export interface RunStepBody { step: string; task?: string; model?: string; epochs?: number; extra?: 'social'; all?: boolean; dataset?: Dataset }
export const modelApi = {
  autoSelect: (task: string) => request<ModelRunInfo>('/models/auto', { method: 'POST', body: JSON.stringify({ task }) }),
  selections: (task?: string) => request<ModelSelectionInfo[]>(`/models/selections?${qs({ task })}`),
  runStep: (body: RunStepBody) => request<{ started: string }>('/pipeline/run', { method: 'POST', body: JSON.stringify(body) }),
}

// (Nam, T-42) tách dữ liệu giả lập khỏi dữ liệu thật ở Tổng quan / Xu hướng
export type DataSource = 'real' | 'sim' | 'all'
export interface DashboardSummary { source: DataSource; sim_posts: number }
export const dashboardApi = {
  summary: (days: number, category: string | undefined, source: DataSource) =>
    request<DashboardSummary>(`/dashboard/summary?${qs({ days, category, source })}`),
}

// (Nam, T-16) gán nhãn: hàng đợi, gán độc lập, độ đồng thuận, nhập CSV, tập vàng
export type LabelTask = 'sentiment' | 'emotion'
export interface LabelNext {
  item: { id: number; clean_text: string; category: string | null; video_title?: string | null; shared: boolean } | null
  progress: { done: number; total: number; remaining: number }
  labels: string[]
}
export interface LabelHistoryItem { item_id: number; label: string; clean_text: string; updated_at: string }
export interface LabelStats {
  task: LabelTask; items: number; by_mode: Record<string, number>; shared_items: number; gold: number
  gold_by_label: Record<string, number>; conflicts: number; labels: string[]
  annotators: { username: string; labeled: number; skipped: number; remaining: number; suspect: number; suspect_ratio: number }[]
  pairs: { a: string; b: string; n: number; agreement: number; kappa: number | null }[]
}
export interface LabelImportReport {
  rows: number; accepted: number; skipped_blank: number; rejected: Record<string, number>; examples: [number, string][]; errors: string[]
}
export interface GoldResult {
  version: string; warnings: string[]; installed?: { installed_to: string; backup: string | null; next: string }
  splits: Record<string, { rows: number; labels: Record<string, number>; sentiment_labels: Record<string, number> }>
}
export const labelingApi = {
  next: (task: LabelTask) => request<LabelNext>(`/labeling/next?${qs({ task })}`),
  submit: (itemId: number, label: string) =>
    request<{ ok: boolean }>(`/labeling/items/${itemId}/label`, { method: 'POST', body: JSON.stringify({ label }) }),
  history: (task: LabelTask) => request<LabelHistoryItem[]>(`/labeling/history?${qs({ task })}`),
  stats: (task: LabelTask) => request<LabelStats>(`/labeling/stats?${qs({ task })}`),
  createBatch: (body: { task: LabelTask; mode: 'random' | 'active'; n: number; shared: number; annotators: string[] }) =>
    request<Record<string, unknown>>('/labeling/batches', { method: 'POST', body: JSON.stringify(body) }),
  importCsv: (body: { task: LabelTask; username: string; csv: string }) =>
    request<LabelImportReport>('/labeling/import', { method: 'POST', body: JSON.stringify(body) }),
  gold: (install: boolean) => request<GoldResult>('/labeling/gold', { method: 'POST', body: JSON.stringify({ install }) }),
}

// ===== (Nam, T-56) Đẩy mô hình đã huấn luyện ở máy khác lên server (gói .sssmodel đã ký) =====
export interface ModelImportStarted { started: boolean; runs: string[]; bytes: number; source_versions: Record<string, string> | null }
export const modelImportApi = {
  /** (T-57) Tải gói lên theo từng phần (/models/import/uploads): vượt giới hạn body của proxy, 4 phần song song,
   *  mỗi phần thử lại tối đa 6 lần. Dừng/đứt mạng thì chọn lại đúng file đó để tải tiếp (server giữ phiên 24 giờ). */
  upload: async (file: File, selectAfter: boolean, onProgress: (pct: number) => void, signal?: AbortSignal): Promise<ModelImportStarted> => {
    const key = `sss-upload:${file.name}:${file.size}:${file.lastModified}`
    type Session = { upload_id: string; size: number; chunk_size?: number; received: [number, number][] }
    let sess: Session | null = null
    let chunk = Number(localStorage.getItem(`${key}:chunk`)) || 0
    const saved = localStorage.getItem(key)
    if (saved && chunk) {
      try { sess = await request<Session>(`/models/import/uploads/${saved}`) } catch { sess = null }
    }
    if (!sess) {
      sess = await request<Session>('/models/import/uploads', { method: 'POST', body: JSON.stringify({ name: file.name, size: file.size }) })
      chunk = sess.chunk_size!
      localStorage.setItem(key, sess.upload_id)
      localStorage.setItem(`${key}:chunk`, String(chunk))
    }
    const { upload_id, received } = sess
    const covered = (o: number) => received.some(([s, e]) => s <= o && Math.min(o + chunk, file.size) <= e)
    const todo: number[] = []
    for (let o = 0; o < file.size; o += chunk) if (!covered(o)) todo.push(o)
    let done = file.size - todo.reduce((n, o) => n + Math.min(chunk, file.size - o), 0)
    onProgress(Math.floor((done / file.size) * 100))
    const sha256 = async (b: ArrayBuffer) => crypto.subtle  // chỉ có trên HTTPS/localhost; HTTP thì bỏ qua (gói vẫn có chữ ký HMAC)
      ? [...new Uint8Array(await crypto.subtle.digest('SHA-256', b))].map((x) => x.toString(16).padStart(2, '0')).join('') : ''
    const sendOne = async (off: number) => {
      const data = await file.slice(off, off + chunk).arrayBuffer()
      const hash = await sha256(data)
      for (let attempt = 0; ; attempt++) {
        if (signal?.aborted) throw new ApiError(0, 'Đã tạm dừng - chọn lại đúng file này để tải tiếp')
        let status = 0
        let detail = ''
        try {
          const res = await fetch(`${BASE_URL}/models/import/uploads/${upload_id}?offset=${off}`, {
            method: 'PUT', body: data, signal,
            headers: { 'Content-Type': 'application/octet-stream', Authorization: `Bearer ${auth.token ?? ''}`, ...(hash ? { 'X-Chunk-Sha256': hash } : {}) },
          })
          if (res.ok) break
          status = res.status
          try { const b = await res.json(); detail = typeof b.detail === 'string' ? b.detail : '' } catch { /* không phải JSON */ }
        } catch (e) {
          if (signal?.aborted) throw new ApiError(0, 'Đã tạm dừng - chọn lại đúng file này để tải tiếp')
          detail = (e as Error).message
        }
        if (status === 401) { auth.set(null); window.dispatchEvent(new Event('sss-logout')) }
        const retry = status === 0 || status === 408 || status === 422 || status === 429 || status >= 500
        if (!retry || attempt >= 5) {
          throw new ApiError(status, status === 413 ? 'Phần tải lên vượt giới hạn của proxy - giảm MODEL_UPLOAD_CHUNK_MB trên server'
            : `${detail || `Tải phần tại byte ${off} thất bại (${status || 'mất kết nối'})`} - chọn lại file để tải tiếp`)
        }
        await new Promise((r) => setTimeout(r, Math.min(1000 * 2 ** attempt, 30000)))
      }
      done += data.byteLength
      onProgress(Math.floor((done / file.size) * 100))
    }
    let next = 0
    let failed = false  // 1 phần lỗi hẳn -> các luồng khác ngừng lấy phần mới
    const worker = async () => {
      try { while (!failed && next < todo.length) await sendOne(todo[next++]) } catch (e) { failed = true; throw e }
    }
    await Promise.all(Array.from({ length: Math.min(4, todo.length) }, worker))
    let res: ModelImportStarted
    for (let i = 0; ; i++) {  // server đang nhập gói khác (423) -> chờ 15 giây rồi kết thúc lại, tối đa 30 phút
      try {
        res = await request<ModelImportStarted>(`/models/import/uploads/${upload_id}/finish?${qs({ select_after: selectAfter })}`, { method: 'POST' })
        break
      } catch (e) {
        if (!(e instanceof ApiError) || e.status !== 423 || i >= 120 || signal?.aborted) throw e
        onProgress(100)
        await new Promise((r) => setTimeout(r, 15000))
      }
    }
    localStorage.removeItem(key)
    localStorage.removeItem(`${key}:chunk`)
    return res
  },
  /** Lượt nhập gần nhất (bước model-import trong pipeline_runs). */
  lastRun: () => request<PipelineRunsResponse>(`/pipeline/runs?${qs({ page: 1, step: 'model-import' })}`),
}

// (Nam, T-58) đóng gói mô hình (.sssmodel) từ webapp, chạy dự đoán bằng mô hình chọn, xem kết quả theo mô hình
export interface ExportInfo { name: string; size: number; created_at: string; primary?: string[]; runs?: string[] }
export interface PredictedModel {
  run_code: string; task: 'sentiment' | 'emotion'; model_name: string; version: number | null; selected: boolean; predicted: number
}
/** Mô hình để xem kết quả / chạy dự đoán; bỏ trống = mô hình đang dùng. */
export interface ModelChoice { sentiment_run?: string; emotion_run?: string }
export interface RunStepBody { sentiment_run?: string; emotion_run?: string }
export interface AnalysisQuery { sentiment_run?: string; emotion_run?: string }

type SaveHandle = { createWritable: () => Promise<{ write: (d: Uint8Array) => Promise<void>; close: () => Promise<void>; abort: () => Promise<void> }> }
type SavePicker = (o: { suggestedName: string }) => Promise<SaveHandle>

export const exportApi = {
  list: () => request<ExportInfo[]>('/models/exports'),
  create: (run_codes: string[], selected = false) =>
    request<ExportInfo>('/models/exports', { method: 'POST', body: JSON.stringify({ run_codes, selected }) }),
  remove: (name: string) => request<{ deleted: string }>(`/models/exports/${encodeURIComponent(name)}`, { method: 'DELETE' }),
  /** Tải gói về máy. Trình duyệt có showSaveFilePicker (Chrome/Edge, https) thì ghi thẳng ra đĩa theo luồng,
   *  không giữ cả gói ~1 GB trong RAM; trình duyệt khác thì gom thành Blob rồi tải. Trả false nếu người dùng hủy. */
  download: async (name: string, onProgress?: (percent: number) => void): Promise<boolean> => {
    const picker = (window as unknown as { showSaveFilePicker?: SavePicker }).showSaveFilePicker
    let handle: SaveHandle | null = null
    if (picker) {
      try { handle = await picker({ suggestedName: name }) } catch { return false }  // hộp thoại lưu phải mở ngay khi bấm
    }
    const res = await fetch(`${BASE_URL}/models/exports/${encodeURIComponent(name)}`,
      { headers: auth.token ? { Authorization: `Bearer ${auth.token}` } : {} })
    if (!res.ok || !res.body) {
      let detail = ''
      try { detail = (await res.json()).detail } catch { /* không phải JSON */ }
      throw new ApiError(res.status, detail || `Tải gói thất bại (${res.status})`)
    }
    const total = Number(res.headers.get('content-length') || 0)
    const reader = res.body.getReader()
    let got = 0
    if (handle) {
      const w = await handle.createWritable()
      try {
        for (;;) {
          const { done, value } = await reader.read()
          if (done) break
          await w.write(value)
          got += value.length
          if (total) onProgress?.(Math.floor((got / total) * 100))
        }
        await w.close()
      } catch (e) { await w.abort().catch(() => {}); throw e }
      return true
    }
    const parts: Uint8Array[] = []
    for (;;) {
      const { done, value } = await reader.read()
      if (done) break
      parts.push(value)
      got += value.length
      if (total) onProgress?.(Math.floor((got / total) * 100))
    }
    const url = URL.createObjectURL(new Blob(parts as BlobPart[], { type: 'application/octet-stream' }))
    const a = Object.assign(document.createElement('a'), { href: url, download: name })
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 60_000)
    return true
  },
}

export const predictApi = {
  /** Các mô hình đã có kết quả dự đoán (và mô hình đang dùng). */
  models: () => request<PredictedModel[]>('/dashboard/models'),
  summary: (days: number, category: string | undefined, source: DataSource, choice: ModelChoice) =>
    request<DashboardSummary>(`/dashboard/summary?${qs({ days, category, source, ...choice })}`),
}
/** Lịch sử chạy pipeline có phân trang + lọc bước (dùng cho DataTable). */
export const runsApi = {
  list: (p: { page: number; page_size: number; step?: string; dataset?: Dataset }) => request<PipelineRunsResponse>(`/pipeline/runs?${qs(p)}`),
}
/** Nhật ký truy cập có chọn số dòng/trang (dùng cho DataTable). */
export const auditApi = {
  list: (p: { page: number; page_size: number; username?: string; action?: string; failed_only?: boolean }) =>
    request<{ items: AuditItem[]; total: number }>(`/audit?${qs(p)}`),
}
/** (Nam, T-58) Nội dung một gói đã đóng: các mô hình bên trong. here: same = máy này đã có đúng bản này, conflict = cùng mã khác nội dung, new = chưa có. */
export interface ExportRunInfo {
  run_code: string; task: 'sentiment' | 'emotion'; model_key: string; model_name: string; version: number | null; dataset: string
  accuracy: number; f1_macro: number; f1_social: number | null; created_at: string; files: number; size: number
  primary: boolean; member: boolean; here: 'same' | 'conflict' | 'new'
}
export interface ExportDetail extends Omit<ExportInfo, "runs" | "primary"> { exported_at: string; versions: Record<string, string> | null; runs: ExportRunInfo[] }
export const exportInfoApi = {
  get: (name: string) => request<ExportDetail>(`/models/exports/${encodeURIComponent(name)}/info`),
}
