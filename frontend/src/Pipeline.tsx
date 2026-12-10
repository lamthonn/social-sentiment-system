import { useCallback, useEffect, useState } from 'react'
import { Alert, Button, Card, Radio, Select, Space, Steps, Tag, Typography, message } from 'antd'
import { api, modelApi, runsApi, type ModelChoice, type ModelRunInfo, type PipelineRunInfo, type PipelineRunsResponse, type RunStepBody } from './api'
import DataTable, { viewColumn, type FilterValues } from './DataTable'
import { RunInfoModal, duration } from './RunInfo'
import { RUN_STATUS, STEP_LABEL, TASK_LABEL, fmtTime } from './ui'

const { Text, Paragraph } = Typography
const DATASET_STEPS = ['collect', 'clean', 'predict']
const withDataset = (b: RunStepBody): RunStepBody => (DATASET_STEPS.includes(b.step) ? { ...b, dataset: 'predict' } : b)
const FLOW = [
  { step: 'collect', title: 'Thu thập', desc: 'PL-01' }, { step: 'clean', title: 'Làm sạch', desc: 'PL-02' },
  { step: 'predict', title: 'Dự đoán', desc: 'PL-07' }, { step: 'trends', title: 'Xu hướng', desc: 'PL-07' },
  { step: 'monitor', title: 'Giám sát', desc: 'PL-08' },
]
const EXTRA_STEP: Record<string, string> = { train: 'Huấn luyện (mọi bài toán)', 'model-import': 'Nhập mô hình' }
const STEP_FILTER = ['collect', 'clean', 'predict', 'trends', 'monitor', 'train', 'assess', 'datasets', 'model-import', 'label-queue', 'simulate']

/** Chuỗi xử lý của menu 2 (bộ dữ liệu DỰ ĐOÁN): thu thập, làm sạch, dự đoán, xu hướng, giám sát.
 *  (Nam, T-58) Chọn mô hình cho lượt dự đoán (mặc định: mô hình đang dùng); kết quả từng lượt xem bằng modal. */
export default function Pipeline() {
  const [data, setData] = useState<PipelineRunsResponse | null>(null)
  const [paging, setPaging] = useState({ page: 1, page_size: 20 })
  const [filters, setFilters] = useState<FilterValues>({})
  const [view, setView] = useState<PipelineRunInfo | null>(null)
  const [runs, setRuns] = useState<ModelRunInfo[]>([])
  const [mode, setMode] = useState<'default' | 'pick'>('default')
  const [choice, setChoice] = useState<ModelChoice>({})

  const load = useCallback(() => runsApi.list({ ...paging, step: filters.step as string | undefined })
    .then(setData).catch((e) => message.error(e.message)), [paging, filters])
  useEffect(() => { load() }, [load])
  useEffect(() => { api.modelRuns().then(setRuns).catch(() => setRuns([])) }, [])
  useEffect(() => { // tự làm mới khi có bước đang chạy
    const running = data?.running.length || data?.items.some((r) => r.status === 'running')
    if (!running) return
    const t = setInterval(load, 4000)
    return () => clearInterval(t)
  }, [data, load])

  const run = async (body: RunStepBody) => {
    const withModel = ['predict', 'run'].includes(body.step) && mode === 'pick' ? { ...body, ...choice } : body
    try {
      await modelApi.runStep(withDataset(withModel))
      message.success(`Đã bắt đầu: ${STEP_LABEL[body.step] ?? (body.step === 'run' ? 'cả chuỗi' : body.step)}`)
      setTimeout(load, 800)
    } catch (e) { message.error((e as Error).message) }
  }
  // collect/clean/predict chạy theo bộ dữ liệu; lượt cũ không ghi bộ dữ liệu thuộc bộ train nên không tính ở đây
  const forPredict = (r: PipelineRunInfo) => !DATASET_STEPS.includes(r.step) || (typeof r.info === 'object' && r.info?.dataset === 'predict')
  const lastStatus = (step: string) => data?.items.find((r) => r.step === step && forPredict(r))?.status
  const busy = (step: string) => data?.running.includes(DATASET_STEPS.includes(step) ? `${step}:predict` : step)

  return (
    <Space direction="vertical" size={16} style={{ width: '100%' }}>
      <Card title="Chạy dự đoán trên dữ liệu thu thập" size="small"
        extra={<Button type="primary" onClick={() => run({ step: 'run' })} loading={busy('run')}>Chạy cả chuỗi</Button>}>
        <Space direction="vertical" size={12} style={{ width: '100%' }}>
          <Space wrap align="start">
            <Text strong>Mô hình dự đoán:</Text>
            <Radio.Group value={mode} onChange={(e) => setMode(e.target.value)} options={[
              { value: 'default', label: 'Mô hình mặc định (đang dùng)' }, { value: 'pick', label: 'Chọn mô hình trong danh sách' },
            ]} />
          </Space>
          {mode === 'default' ? (
            <Space wrap>
              {(['sentiment', 'emotion'] as const).map((t) => {
                const cur = runs.find((r) => r.task === t && r.selected)
                return <Text key={t} type="secondary">{TASK_LABEL[t].split(' (')[0]}: {cur ? <><Text code>{cur.run_code}</Text></> : <Tag>chưa có</Tag>}</Text>
              })}
            </Space>
          ) : (
            <Space wrap>
              {(['sentiment', 'emotion'] as const).map((t) => {
                const key = t === 'sentiment' ? 'sentiment_run' : 'emotion_run'
                return (
                  <Space key={t}>
                    <Text>{TASK_LABEL[t].split(' (')[0]}:</Text>
                    <Select style={{ width: 360 }} allowClear showSearch optionFilterProp="search" placeholder="Mặc định (mô hình đang dùng)"
                      value={choice[key]} onChange={(v) => setChoice({ ...choice, [key]: v })} popupMatchSelectWidth={false}
                      options={runs.filter((r) => r.task === t).map((r) => ({
                        value: r.run_code, search: `${r.run_code} ${r.model_name}`,
                        label: <Space size={4}>{r.model_name} <Tag>v{r.version}</Tag>{r.selected && <Tag color="green">đang dùng</Tag>}
                          {r.validation?.passed ? null : <Tag color="red">chưa qua kiểm định</Tag>}</Space>,
                      }))} />
                  </Space>
                )
              })}
            </Space>
          )}
          {mode === 'pick' && <Alert type="info" showIcon message="Mô hình chọn ở đây chỉ dùng cho lượt dự đoán này, không đổi mô hình đang dùng.
            Kết quả được lưu riêng theo mô hình; xem ở tab Tổng quan / Bài đã phân tích bằng ô &quot;Xem kết quả của mô hình&quot;." />}
          <Steps size="small" items={FLOW.map((f) => {
            const st = lastStatus(f.step)
            return { title: f.title, description: <>{f.desc}<br /><Button size="small" style={{ marginTop: 6 }} loading={busy(f.step)} onClick={() => run({ step: f.step })}>Chạy</Button></>,
              status: st === 'failed' ? 'error' : st === 'success' ? 'finish' : st === 'running' ? 'process' : 'wait' }
          })} />
          <Paragraph type="secondary" style={{ margin: 0 }}>
            Chuỗi này chạy trên bộ dữ liệu dự đoán. Thu thập cần YouTube API key trong <Text code>.env</Text>; nếu chưa có, bước này được ghi là "Bỏ qua". Thu thập liên tục bật ở mục Thu thập của menu Dự đoán.
          </Paragraph>
        </Space>
      </Card>

      <DataTable<PipelineRunInfo>
        title="Lịch sử chạy (mọi bước)" rowKey="id" dataSource={data?.items} loading={!data} unit="lượt"
        server={{ total: data?.total ?? 0, page: paging.page, pageSize: paging.page_size, onChange: (page, page_size) => setPaging({ page, page_size }) }}
        filterValues={filters} onFiltersChange={(f) => { setFilters(f); setPaging((p) => ({ ...p, page: 1 })) }}
        filters={[{ key: 'step', type: 'select', placeholder: 'Bước', width: 200, options: STEP_FILTER.map((s) => ({ value: s, label: EXTRA_STEP[s] ?? STEP_LABEL[s] ?? s })) }]}
        toolbar={<Button size="small" onClick={load}>Làm mới</Button>}
        onRow={(r) => ({ onDoubleClick: () => setView(r) })}
        columns={[
          { title: '#', dataIndex: 'id', width: 70 },
          { title: 'Bước', dataIndex: 'step', render: (v: string) => STEP_LABEL[v] ?? (v === 'model-import' ? 'Nhập mô hình' : v) },
          { title: 'Trạng thái', dataIndex: 'status', render: (v: string) => <Tag color={RUN_STATUS[v]?.color}>{RUN_STATUS[v]?.label ?? v}</Tag> },
          { title: 'Kết quả', key: 'sum', render: (_: unknown, r) => <RunSummary r={r} /> },
          { title: 'Bắt đầu', dataIndex: 'started_at', render: fmtTime },
          { title: 'Thời lượng', key: 'dur', render: (_: unknown, r) => duration(r) },
          { title: 'Vào → ra', key: 'io', align: 'right', render: (_: unknown, r) => `${r.records_in.toLocaleString('vi-VN')} → ${r.records_out.toLocaleString('vi-VN')}` },
          { title: 'Người chạy', dataIndex: 'triggered_by' },
          viewColumn<PipelineRunInfo>(setView, { tip: 'Xem kết quả lượt chạy' }),
        ]}
      />
      <RunInfoModal run={view} onClose={() => setView(null)} />
    </Space>
  )
}

/** Tóm tắt ngắn kết quả một lượt chạy (hiển thị trong bảng). */
export function RunSummary({ r }: { r: PipelineRunInfo }) {
  const i = r.info
  if (!i) return <Text type="secondary">—</Text>
  if (typeof i === 'string') return <Text type={r.status === 'failed' ? 'danger' : 'secondary'} ellipsis style={{ maxWidth: 280 }} title={i}>{i}</Text>
  if (r.step === 'predict') {
    return <Space size={4} wrap>{(['sentiment', 'emotion'] as const).map((t) => {
      const x = i[t] as { labeled?: number; default?: boolean } | string | undefined
      return typeof x === 'object' && x
        ? <Tag key={t} color={x.default === false ? 'orange' : 'blue'}>{t === 'sentiment' ? 'Quan điểm' : 'Cảm xúc'}: {(x.labeled ?? 0).toLocaleString('vi-VN')} bài</Tag>
        : null
    })}</Space>
  }
  if (r.step === 'monitor') {
    const n = ((i.alerts as unknown[] | undefined) ?? []).length
    return n ? <Tag color="warning">{n} cảnh báo</Tag> : <Tag color="success">không cảnh báo</Tag>
  }
  if (r.step === 'trends') return <Tag>{String(i.source_label ?? i.source ?? '')}</Tag>
  if (r.step.startsWith('train')) return <Text code>{String(i.run_code ?? '')}</Text>
  if (r.step === 'clean') return <Text type="secondary">{Number(i.lang_vi ?? 0).toLocaleString('vi-VN')} tiếng Việt · {Number(i.spam ?? 0)} spam</Text>
  if (r.step === 'model-import') return i.error ? <Text type="danger" ellipsis style={{ maxWidth: 280 }}>{String(i.error)}</Text> : <Text type="secondary">{((i.imported as string[] | undefined) ?? []).length} mô hình</Text>
  return <Text type="secondary">—</Text>
}
