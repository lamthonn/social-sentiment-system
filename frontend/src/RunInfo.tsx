// (Nam, T-58) Hiển thị kết quả một lượt chạy pipeline (pipeline_runs.message) bằng nhãn tiếng Việt thay cho chuỗi JSON.
// Bước dự đoán / xu hướng / giám sát có cách hiển thị riêng; bước khác dùng bộ hiển thị chung theo KEY_LABEL.
import type { ReactNode } from 'react'
import { Alert, Card, Col, Descriptions, Modal, Row, Space, Statistic, Tag, Typography } from 'antd'
import type { PipelineRunInfo } from './api'
import DataTable from './DataTable'
import { EMOTION_COLOR, RUN_STATUS, SENTIMENT_COLOR, STEP_LABEL, TASK_LABEL, TREND_TAG, fmtTime } from './ui'

const { Text } = Typography

const KEY_LABEL: Record<string, string> = {
  dataset: 'Bộ dữ liệu', total_posts: 'Tổng số bài', inserted: 'Bài mới', skipped_duplicates: 'Bỏ qua (trùng)',
  with_hashtags: 'Có hashtag', spam: 'Spam', duplicate: 'Trùng lặp', pii_masked: 'Đã che thông tin cá nhân',
  lang_vi: 'Tiếng Việt', lang_other: 'Ngôn ngữ khác', recleaned_old_version: 'Làm sạch lại (bản cũ)',
  sentiment: 'Quan điểm', emotion: 'Cảm xúc', model: 'Mô hình', labeled: 'Số bài đã gán nhãn', default: 'Mô hình mặc định',
  source: 'Nguồn dữ liệu', source_label: 'Nguồn', hashtags: 'Hashtag', trend_labels: 'Nhãn xu hướng', note: 'Ghi chú',
  posts_24h: 'Bài trong 24 giờ', posts_7d: 'Bài trong 7 ngày', sim: 'Dữ liệu giả lập', spam_ratio_7d: 'Tỷ lệ spam 7 ngày',
  non_vi_ratio_7d: 'Tỷ lệ không phải tiếng Việt 7 ngày', predicted_7d: 'Phân bố dự đoán 7 ngày',
  train_distribution: 'Phân bố tập huấn luyện', js_distance: 'Độ lệch phân bố (Jensen-Shannon)',
  low_confidence_ratio: 'Tỷ lệ dự đoán độ tin cậy thấp', failed_runs_7d: 'Lượt chạy lỗi 7 ngày',
  security_alerts_24h: 'Cảnh báo an ninh 24 giờ', alerts: 'Cảnh báo', run_code: 'Mã lần huấn luyện', model_name: 'Mô hình',
  accuracy: 'Accuracy', f1_macro: 'F1 test UIT', f1_social: 'F1 MXH', validation_passed: 'Qua kiểm định',
  vsfc: 'UIT-VSFC', vsmec: 'UIT-VSMEC', version: 'Phiên bản', splits: 'Số mẫu theo tập', train: 'Train', validation: 'Validation',
  test: 'Test', task: 'Bài toán', candidates: 'Ứng viên', exported: 'Đã xuất', already_labeled: 'Đã gán trước đó',
  median_margin_queue: 'Biên trung vị (hàng đợi)', median_margin_all: 'Biên trung vị (tất cả)', by_category: 'Theo chủ đề thu thập',
  moved_to: 'Chuyển sang', imported: 'Đã nhập', skipped: 'Bỏ qua (đã có)', results: 'Kết quả', error: 'Lỗi', passed: 'Qua kiểm định',
  file: 'File', source_versions: 'Thư viện máy nguồn', local_versions: 'Thư viện máy này', selected_sentiment: 'Chọn quan điểm',
  selected_emotion: 'Chọn cảm xúc', f1_social_source: 'F1 MXH ở máy nguồn', f1_social_scored_here: 'Chấm F1 MXH tại đây',
  message: 'Thông báo', reason: 'Lý do', videos: 'Video', comments: 'Bình luận', quota: 'Quota',
}
const VALUE_LABEL: Record<string, string> = { predict: 'Bộ dự đoán', real: 'Dữ liệu thật', sim: 'Dữ liệu giả lập' }

const isRatio = (k: string) => /ratio|share|_rate$/.test(k)
const isScore = (k: string) => /^(accuracy|f1|precision|recall|js_distance|median_margin)/.test(k)

function Value({ k, v }: { k: string; v: unknown }): ReactNode {
  if (v === null || v === undefined || v === '') return <Text type="secondary">—</Text>
  if (typeof v === 'boolean') return v ? <Tag color="green">Có</Tag> : <Tag>Không</Tag>
  if (typeof v === 'number') {
    if (isRatio(k)) return `${(v * 100).toFixed(1)}%`
    if (isScore(k) || !Number.isInteger(v)) return v.toFixed(3)
    return v.toLocaleString('vi-VN')
  }
  if (typeof v === 'string') return k === 'run_code' || k === 'model' || /^(sentiment|emotion)-/.test(v) ? <Text code>{v}</Text> : (VALUE_LABEL[v] ?? v)
  if (Array.isArray(v)) {
    if (!v.length) return <Text type="secondary">không có</Text>
    if (v.every((x) => typeof x !== 'object' || x === null)) return <Space size={[4, 4]} wrap>{v.map((x, i) => <Tag key={i}>{String(x)}</Tag>)}</Space>
    const cols = [...new Set(v.flatMap((x) => Object.keys(x as object)))]
    return <DataTable bordered={false} size="small" rowKey={(_, i) => String(i)} dataSource={v as Record<string, unknown>[]} pageSize={5}
      columns={cols.map((c) => ({ title: KEY_LABEL[c] ?? c, dataIndex: c, render: (x: unknown) => <Value k={c} v={x} /> }))} />
  }
  const obj = v as Record<string, unknown>
  const entries = Object.entries(obj)
  // phân bố nhãn {nhãn: số}: hiện thành thẻ màu
  if (entries.length && entries.length <= 12 && entries.every(([, x]) => typeof x === 'number')) {
    return <Space size={[4, 4]} wrap>{entries.map(([label, n]) => (
      <Tag key={label} color={SENTIMENT_COLOR[label] ?? EMOTION_COLOR[label] ?? TREND_TAG[label]}>
        {KEY_LABEL[label] ?? label}: <b><Value k={k} v={n} /></b>
      </Tag>
    ))}</Space>
  }
  return <InfoDescriptions info={obj} />
}

export function InfoDescriptions({ info, skip = [] }: { info: Record<string, unknown>; skip?: string[] }) {
  const items = Object.entries(info).filter(([k]) => !skip.includes(k))
  if (!items.length) return null
  return (
    <Descriptions size="small" bordered column={1} styles={{ label: { width: 230 } }}
      items={items.map(([k, v]) => ({ key: k, label: KEY_LABEL[k] ?? k, children: <Value k={k} v={v} /> }))} />
  )
}

function PredictInfo({ info }: { info: Record<string, unknown> }) {
  return (
    <Space direction="vertical" style={{ width: '100%' }}>
      <Text>Bộ dữ liệu: <Tag>{VALUE_LABEL[String(info.dataset)] ?? String(info.dataset ?? '—')}</Tag></Text>
      <Row gutter={[12, 12]}>
        {(['sentiment', 'emotion'] as const).map((t) => {
          const r = info[t]
          return (
            <Col xs={24} md={12} key={t}>
              <Card size="small" title={TASK_LABEL[t]}>
                {typeof r === 'object' && r ? (() => {
                  const x = r as { model?: string; labeled?: number; default?: boolean }
                  return (
                    <Space direction="vertical" size={4}>
                      <Statistic title="Bài được gán nhãn" value={x.labeled ?? 0} groupSeparator="." />
                      <Text>Mô hình: <Text code>{x.model}</Text></Text>
                      {x.default === false ? <Tag color="orange">mô hình chọn riêng cho lượt này</Tag> : <Tag color="green">mô hình đang dùng</Tag>}
                    </Space>
                  )
                })() : <Text type="secondary">{String(r ?? 'không chạy')}</Text>}
              </Card>
            </Col>
          )
        })}
      </Row>
    </Space>
  )
}

function TrendsInfo({ info }: { info: Record<string, unknown> }) {
  const hashtags = (info.hashtags as { hashtag: string; recent: number; trend_label: string }[] | undefined) ?? []
  return (
    <Space direction="vertical" style={{ width: '100%' }}>
      {info.source === 'sim' && <Alert type="warning" showIcon message="Lượt phân tích trên dữ liệu giả lập" />}
      <InfoDescriptions info={info} skip={['hashtags', 'source']} />
      {hashtags.length > 0 && (
        <DataTable title="Hashtag" bordered={false} size="small" rowKey="hashtag" dataSource={hashtags} pageSize={5}
          columns={[
            { title: 'Hashtag', dataIndex: 'hashtag', render: (v: string) => <Tag color="blue">{v}</Tag> },
            { title: '3 ngày gần nhất', dataIndex: 'recent', align: 'right' },
            { title: 'Xu hướng', dataIndex: 'trend_label', render: (v: string) => <Tag color={TREND_TAG[v]}>{v}</Tag> },
          ]} />
      )}
    </Space>
  )
}

function MonitorInfo({ info }: { info: Record<string, unknown> }) {
  const alerts = (info.alerts as string[] | undefined) ?? []
  return (
    <Space direction="vertical" style={{ width: '100%' }}>
      {alerts.length > 0
        ? <Alert type="warning" showIcon message="Cảnh báo giám sát" description={<ul style={{ margin: 0, paddingLeft: 18 }}>{alerts.map((a) => <li key={a}>{a}</li>)}</ul>} />
        : <Alert type="success" showIcon message="Không có cảnh báo" />}
      <InfoDescriptions info={info} skip={['alerts']} />
    </Space>
  )
}

/** Nội dung kết quả của một lượt chạy. */
export function RunInfoView({ run }: { run: PipelineRunInfo }) {
  const info = run.info
  if (info === null || info === undefined || info === '') return <Text type="secondary">Lượt chạy không ghi thêm thông tin.</Text>
  if (typeof info === 'string') return <Alert type={run.status === 'failed' ? 'error' : 'info'} showIcon message={info} />
  if (run.step === 'predict') return <PredictInfo info={info} />
  if (run.step === 'trends') return <TrendsInfo info={info} />
  if (run.step === 'monitor') return <MonitorInfo info={info} />
  if (run.step === 'assess') {
    const rows = Object.entries(info).filter(([, v]) => typeof v === 'object' && v).map(([code, v]) => ({ code, ...(v as { f1_social: number | null; passed: boolean }) }))
    const rest = Object.fromEntries(Object.entries(info).filter(([, v]) => typeof v !== 'object' || !v))
    return (
      <Space direction="vertical" style={{ width: '100%' }}>
        <InfoDescriptions info={rest} />
        <DataTable bordered={false} size="small" rowKey="code" dataSource={rows} title="Kết quả chấm lại"
          columns={[
            { title: 'Mã lần huấn luyện', dataIndex: 'code', render: (v: string) => <Text code>{v}</Text> },
            { title: 'F1 MXH', dataIndex: 'f1_social', align: 'right', render: (v: number | null) => (v == null ? '—' : v.toFixed(3)) },
            { title: 'Kiểm định', dataIndex: 'passed', render: (v: boolean) => (v ? <Tag color="blue">đạt</Tag> : <Tag color="red">không đạt</Tag>) },
          ]} />
      </Space>
    )
  }
  return <InfoDescriptions info={info} />
}

/** Modal xem một lượt chạy: thông tin chung + kết quả. */
export function RunInfoModal({ run, onClose }: { run: PipelineRunInfo | null; onClose: () => void }) {
  const st = run ? RUN_STATUS[run.status] : undefined
  return (
    <Modal open={!!run} onCancel={onClose} footer={null} width={860} destroyOnHidden
      title={run ? `Lượt chạy #${run.id} · ${STEP_LABEL[run.step] ?? run.step}` : ''}>
      {run && (
        <Space direction="vertical" size={16} style={{ width: '100%' }}>
          <Descriptions size="small" column={{ xs: 1, md: 3 }}
            items={[
              { key: 's', label: 'Trạng thái', children: <Tag color={st?.color}>{st?.label ?? run.status}</Tag> },
              { key: 'b', label: 'Bắt đầu', children: fmtTime(run.started_at) },
              { key: 'd', label: 'Thời lượng', children: duration(run) },
              { key: 'i', label: 'Vào → ra', children: `${run.records_in.toLocaleString('vi-VN')} → ${run.records_out.toLocaleString('vi-VN')}` },
              { key: 'u', label: 'Người chạy', children: run.triggered_by },
            ]} />
          <RunInfoView run={run} />
        </Space>
      )}
    </Modal>
  )
}

export function duration(r: PipelineRunInfo): string {
  if (!r.finished_at) return 'đang chạy…'
  const z = (v: string) => (v.endsWith('Z') || v.includes('+') ? v : `${v}Z`)
  const s = Math.max(0, Math.round((+new Date(z(r.finished_at)) - +new Date(z(r.started_at))) / 1000))
  return s >= 120 ? `${Math.floor(s / 60)} phút ${s % 60} giây` : `${s} giây`
}
