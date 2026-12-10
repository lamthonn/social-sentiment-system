import { useCallback, useEffect, useState } from 'react'
import { Button, Card, Checkbox, InputNumber, Popconfirm, Select, Space, Tag, Typography, message } from 'antd'
import { modelApi, runsApi, type PipelineRunInfo, type PipelineRunsResponse, type RunStepBody } from './api'
import DataTable, { viewColumn } from './DataTable'
import { RunSummary } from './Pipeline'
import { RunInfoModal, duration } from './RunInfo'
import { RUN_STATUS, STEP_LABEL, fmtTime } from './ui'

const { Text, Paragraph } = Typography

/** Huấn luyện mô hình (chỉ quản trị) và lịch sử các lượt huấn luyện. Chọn mô hình đang dùng ở mục Danh sách model. */
export default function TrainCard() {
  const [data, setData] = useState<PipelineRunsResponse | null>(null)
  const [train, setTrain] = useState({ task: 'sentiment', model: 'tfidf-lr', epochs: 4, social: true })
  const [paging, setPaging] = useState({ page: 1, page_size: 10 })
  const [view, setView] = useState<PipelineRunInfo | null>(null)
  const load = useCallback(() => runsApi.list({ ...paging, step: 'train' }).then(setData).catch((e) => message.error(e.message)), [paging])

  useEffect(() => { load() }, [load])
  useEffect(() => { // tự làm mới khi có bước đang chạy
    const running = data?.running.length || data?.items.some((r) => r.status === 'running')
    if (!running) return
    const t = setInterval(load, 4000)
    return () => clearInterval(t)
  }, [data, load])

  const run = async (body: RunStepBody) => {
    try {
      await modelApi.runStep(body)
      message.success(`Đã bắt đầu: ${STEP_LABEL[body.step] ?? body.step}`)
      setTimeout(load, 800)
    } catch (e) { message.error((e as Error).message) }
  }
  const busy = (step: string) => data?.running.includes(step)

  return (
    <Space direction="vertical" size={16} style={{ width: '100%' }}>
        <Card title="Dữ liệu huấn luyện và mô hình (chỉ quản trị)" size="small">
          <Space wrap>
            <Button onClick={() => run({ step: 'datasets' })} loading={busy('datasets')}>Chuẩn bị dataset (UIT-VSFC, UIT-VSMEC)</Button>
            <Text type="secondary">Huấn luyện:</Text>
            <Select value={train.task} style={{ width: 200 }} onChange={(task) => setTrain({ ...train, task })}
              options={[{ value: 'sentiment', label: 'Quan điểm 3 lớp' }, { value: 'emotion', label: 'Cảm xúc 7 nhãn' }]} />
            <Select value={train.model} style={{ width: 230 }} onChange={(model) => setTrain({ ...train, model })}
              options={[{ value: 'tfidf-lr', label: 'TF-IDF + Logistic Regression' }, { value: 'tfidf-svm', label: 'TF-IDF + Linear SVM' }, { value: 'bilstm', label: 'BiLSTM (vài phút)' },
                { value: 'visobert', label: 'ViSoBERT (GPU, vài chục phút)' }, { value: 'phobert', label: 'PhoBERT-base-v2 (GPU, vài chục phút)' }]} />
            {['visobert', 'phobert'].includes(train.model) &&<InputNumber min={1} max={10} value={train.epochs} addonAfter="epoch" onChange={(v) => setTrain({ ...train, epochs: v ?? 4 })} />}
            <Checkbox checked={train.social} onChange={(e) => setTrain({ ...train, social: e.target.checked })}>Ghép thêm tập MXH (thích nghi miền)</Checkbox>
            <Button type="primary" loading={busy('train')} onClick={() => run({ step: 'train', task: train.task, model: train.model, epochs: train.epochs, ...(train.social ? { extra: 'social' as const } : {}) })}>Huấn luyện</Button>
          </Space>
          <Space wrap style={{ marginTop: 12 }}>
            <Text type="secondary">Sau khi huấn luyện:</Text>
            <Button loading={busy('train')} onClick={() => run({ step: 'ensemble', task: train.task })}>Tạo mô hình kết hợp (ensemble) cho bài toán đang chọn</Button>
            <Popconfirm title="Chấm lại F1 MXH + cổng kiểm định cho MỌI lần huấn luyện (vài phút, dùng GPU)?" okText="Chạy" cancelText="Hủy"
              onConfirm={() => run({ step: 'assess', all: true })}>
              <Button loading={busy('train')}>Chấm lại tất cả mô hình</Button>
            </Popconfirm>
          </Space>
          <Paragraph type="secondary" style={{ margin: '12px 0 0' }}>
            Mỗi lần huấn luyện tạo một phiên bản mới <Text code>{'<bài toán>-<mô hình>-v<số>-<ngày giờ>'}</Text>, không ghi đè phiên bản cũ.
            Huấn luyện, kết hợp và chấm lại dùng chung GPU nên chạy lần lượt từng việc. Chọn phiên bản đang dùng ở trang Mô hình.
          </Paragraph>
        </Card>
      <DataTable<PipelineRunInfo>
        title="Lịch sử huấn luyện" rowKey="id" dataSource={data?.items} loading={!data} unit="lượt"
        server={{ total: data?.total ?? 0, page: paging.page, pageSize: paging.page_size, onChange: (page, page_size) => setPaging({ page, page_size }) }}
        columns={[
          { title: '#', dataIndex: 'id', width: 70 },
          { title: 'Bài toán', dataIndex: 'step', render: (v: string) => STEP_LABEL[v] ?? v },
          { title: 'Trạng thái', dataIndex: 'status', render: (v: string) => <Tag color={RUN_STATUS[v]?.color}>{RUN_STATUS[v]?.label ?? v}</Tag> },
          { title: 'Mô hình tạo ra', key: 'sum', render: (_: unknown, r) => <RunSummary r={r} /> },
          { title: 'Bắt đầu', dataIndex: 'started_at', render: fmtTime },
          { title: 'Thời lượng', key: 'dur', render: (_: unknown, r) => duration(r) },
          { title: 'Người chạy', dataIndex: 'triggered_by' },
          viewColumn<PipelineRunInfo>(setView, { tip: 'Xem kết quả huấn luyện' }),
        ]}
      />
      <RunInfoModal run={view} onClose={() => setView(null)} />
    </Space>
  )
}
