import { useCallback, useEffect, useState } from 'react'
import { Button, Card, Space, Steps, Table, Tag, Typography, message } from 'antd'
import { api, modelApi, type PipelineRunInfo, type PipelineRunsResponse, type RunStepBody } from './api'
import { RUN_STATUS, STEP_LABEL, fmtTime } from './ui'

const { Text, Paragraph } = Typography
const DATASET_STEPS = ['collect', 'clean', 'predict']
const withDataset = (b: RunStepBody): RunStepBody => (DATASET_STEPS.includes(b.step) ? { ...b, dataset: 'predict' } : b)
const FLOW = [
  { step: 'collect', title: 'Thu thập', desc: 'PL-01' }, { step: 'clean', title: 'Làm sạch', desc: 'PL-02' },
  { step: 'predict', title: 'Dự đoán', desc: 'PL-07' }, { step: 'trends', title: 'Xu hướng', desc: 'PL-07' },
  { step: 'monitor', title: 'Giám sát', desc: 'PL-08' },
]

/** Chuỗi xử lý của menu 2 (bộ dữ liệu DỰ ĐOÁN): thu thập, làm sạch, dự đoán, xu hướng, giám sát. */
export default function Pipeline() {
  const [data, setData] = useState<PipelineRunsResponse | null>(null)
  const [page, setPage] = useState(1)
  const load = useCallback(() => api.pipelineRuns(page).then(setData).catch((e) => message.error(e.message)), [page])

  useEffect(() => { load() }, [load])
  useEffect(() => { // tự làm mới khi có bước đang chạy
    const running = data?.running.length || data?.items.some((r) => r.status === 'running')
    if (!running) return
    const t = setInterval(load, 4000)
    return () => clearInterval(t)
  }, [data, load])

  const run = async (body: RunStepBody) => {
    try {
      await modelApi.runStep(withDataset(body))
      message.success(`Đã bắt đầu: ${STEP_LABEL[body.step] ?? body.step}`)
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
        <Steps size="small" items={FLOW.map((f) => {
          const st = lastStatus(f.step)
          return { title: f.title, description: <>{f.desc}<br /><Button size="small" style={{ marginTop: 6 }} loading={busy(f.step)} onClick={() => run({ step: f.step })}>Chạy</Button></>,
            status: st === 'failed' ? 'error' : st === 'success' ? 'finish' : st === 'running' ? 'process' : 'wait' }
        })} />
        <Paragraph type="secondary" style={{ margin: '12px 0 0' }}>
          Chuỗi này chạy trên bộ dữ liệu dự đoán. Thu thập cần YouTube API key trong <Text code>.env</Text>; nếu chưa có, bước này được ghi là "Bỏ qua". Thu thập liên tục bật ở mục Thu thập của menu Dự đoán.
        </Paragraph>
      </Card>

      <Card title="Lịch sử chạy (mọi bước)" size="small">
        <Table<PipelineRunInfo>
          rowKey="id" dataSource={data?.items} loading={!data} size="middle"
          pagination={{ current: page, pageSize: 30, total: data?.total, onChange: setPage }}
          expandable={{ expandedRowRender: (r) => <pre style={{ margin: 0, whiteSpace: 'pre-wrap', fontSize: 12 }}>{typeof r.info === 'string' ? r.info : JSON.stringify(r.info, null, 2)}</pre> }}
          columns={[
            { title: '#', dataIndex: 'id', width: 60 },
            { title: 'Bước', dataIndex: 'step', render: (v) => STEP_LABEL[v] ?? v },
            { title: 'Trạng thái', dataIndex: 'status', render: (v) => <Tag color={RUN_STATUS[v]?.color}>{RUN_STATUS[v]?.label ?? v}</Tag> },
            { title: 'Bắt đầu', dataIndex: 'started_at', render: fmtTime },
            { title: 'Thời lượng', render: (_, r) => (r.finished_at ? `${Math.max(0, Math.round((+new Date(r.finished_at + 'Z') - +new Date(r.started_at + 'Z')) / 1000))} giây` : '…') },
            { title: 'Vào → ra', render: (_, r) => `${r.records_in} → ${r.records_out}` },
            { title: 'Người chạy', dataIndex: 'triggered_by' },
          ]}
        />
      </Card>
    </Space>
  )
}
