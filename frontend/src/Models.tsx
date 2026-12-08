import { useEffect, useState } from 'react'
import { Alert, Button, Card, Collapse, Descriptions, Popconfirm, Space, Spin, Table, Tag, Typography, message } from 'antd'
import { api, modelApi, type ExperimentInfo, type ModelRunInfo, type ModelSelectionInfo } from './api'
import { TASK_LABEL, fmtTime, pct } from './ui'
import ModelImport from './ModelImport'

const { Text, Paragraph } = Typography

export default function Models({ isAdmin }: { isAdmin: boolean }) {
  const [runs, setRuns] = useState<ModelRunInfo[] | null>(null)
  const [history, setHistory] = useState<ModelSelectionInfo[]>([])
  const [error, setError] = useState<string | null>(null)
  const load = () => {
    api.modelRuns().then(setRuns).catch((e) => setError(e.message))
    modelApi.selections().then(setHistory).catch(() => setHistory([]))  // viewer không có quyền xem lịch sử -> ẩn
  }
  useEffect(() => { load() }, [])

  const afterChange = (code: string, task: string) => {
    message.success(`Đã chuyển ${TASK_LABEL[task]} sang ${code}. Chạy bước Dự đoán (menu Dự đoán › Chạy dự đoán) để gán nhãn lại bằng phiên bản này.`, 6)
    load()
  }
  const choose = async (r: { id: number; run_code: string; task: string }) => {
    try {
      await api.selectModel(r.id)
      afterChange(r.run_code, r.task)
    } catch (e) { message.error((e as Error).message) }
  }
  const backToAuto = async (task: string) => {
    try {
      const r = await modelApi.autoSelect(task)
      afterChange(r.run_code, task)
    } catch (e) { message.error((e as Error).message) }
  }

  if (error) return <Alert type="error" showIcon message={error} />
  if (!runs) return <Spin />

  return (
    <Space direction="vertical" size={16} style={{ width: '100%' }}>
      <Paragraph type="secondary" style={{ margin: 0 }}>
        Mỗi dòng là một lần huấn luyện. <b>F1 test UIT</b>: trên tập test của bộ dữ liệu gốc. <b>F1 MXH</b>: trên cùng một tập bình luận
        mạng xã hội cho mọi mô hình. Đây là tiêu chí chọn mô hình (QD-12), và chỉ mô hình <Tag color="blue">qua kiểm định</Tag>
        (artifact toàn vẹn, không hỏng lớp, bất biến với SĐT/URL) mới được chọn. Mô hình <Tag color="green">đang dùng</Tag> gán nhãn
        cho dữ liệu thu thập ở bước Dự đoán.
      </Paragraph>
      {(['sentiment', 'emotion'] as const).map((task) => {
        const list = runs.filter((r) => r.task === task)
        const best = Math.max(...list.map((r) => r.f1_macro))
        const bestSocial = Math.max(...list.map((r) => r.f1_social ?? -1))
        const cur = list.find((r) => r.selected)
        const manual = cur && cur.selected_by !== 'auto'
        return (
          <Card key={task} title={TASK_LABEL[task]} size="small" extra={cur ? (
            <Space wrap>
              <Text type="secondary">Đang dùng:</Text><Text code>{cur.run_code}</Text>
              {manual ? <Tag color="orange">ghim tay bởi {cur.selected_by}</Tag> : <Tag color="green">tự động (QD-12)</Tag>}
              {isAdmin && manual && (
                <Popconfirm title="Bỏ ghim? Hệ thống sẽ chọn phiên bản có F1 MXH cao nhất và tự đổi khi có phiên bản tốt hơn."
                  onConfirm={() => backToAuto(task)} okText="Về tự động" cancelText="Hủy">
                  <Button size="small">Về chọn tự động</Button>
                </Popconfirm>
              )}
            </Space>
          ) : <Tag>chưa có mô hình được chọn</Tag>}>
            <Table<ModelRunInfo>
              rowKey="id" dataSource={list} pagination={false} size="middle"
              expandable={{ expandedRowRender: (r) => <RunDetail r={r} /> }}
              columns={[
                { title: 'Mô hình', dataIndex: 'model_name', render: (v, r) => (
                  <Space direction="vertical" size={0}>
                    <Space>{v}{r.selected && <Tag color="green">đang dùng</Tag>}
                      {r.params?.imported ? <Tag color="purple" title={`Nhập lúc ${String((r.params.imported as { at?: string }).at ?? '')}`}>nhập từ máy khác</Tag> : null}</Space>
                    <Text type="secondary" style={{ fontSize: 12 }}>{r.run_code}</Text>
                  </Space>) },
                { title: 'Phiên bản', dataIndex: 'version', align: 'center', render: (v: number | null) => (v == null ? '-' : <Tag>v{v}</Tag>) },
                { title: 'Dữ liệu huấn luyện', dataIndex: 'dataset', render: (v: string) => (v.includes('+social') ? 'UIT + MXH' : 'UIT') },
                { title: 'Accuracy', dataIndex: 'accuracy', align: 'right', render: pct },
                { title: 'F1 test UIT', dataIndex: 'f1_macro', align: 'right', render: (v: number) => <Text strong={v === best}>{pct(v)}</Text> },
                { title: 'F1 MXH', dataIndex: 'f1_social', align: 'right', render: (v: number | null) => (v == null ? '-' : <Text strong={v === bestSocial}>{pct(v)}</Text>) },
                { title: 'Kiểm định', dataIndex: 'validation', render: (v: ModelRunInfo['validation']) => (v == null ? <Tag>chưa chấm</Tag>
                  : v.passed ? <Tag color="blue">đạt</Tag>
                  : <Tag color="red" title={Object.entries(v.checks).filter(([, c]) => !c.ok).map(([k]) => k).join(', ')}>không đạt</Tag>) },
                { title: 'Precision', dataIndex: 'precision_macro', align: 'right', render: pct },
                { title: 'Recall', dataIndex: 'recall_macro', align: 'right', render: pct },
                { title: 'Thời gian huấn luyện', dataIndex: 'train_seconds', align: 'right', render: (v: number) => (v >= 120 ? `${Math.round(v / 60)} phút` : `${Math.round(v)} giây`) },
                { title: 'Ngày chạy', dataIndex: 'created_at', render: fmtTime },
                ...(isAdmin ? [{ title: '', width: 110, render: (_: unknown, r: ModelRunInfo) => (r.selected || !r.validation?.passed ? null : (
                  <Popconfirm title="Dùng mô hình này để gán nhãn dữ liệu mới?" onConfirm={() => choose(r)} okText="Chọn" cancelText="Hủy">
                    <Button size="small">Chọn dùng</Button>
                  </Popconfirm>
                )) }] : []),
              ]}
            />
          </Card>
        )
      })}
      {isAdmin && <ModelImport onDone={load} />}
      {history.length > 0 && <SelectionHistory items={history} runs={runs} isAdmin={isAdmin} onRevert={choose} />}
      <Experiments />
    </Space>
  )
}

// (Nam, T-34) lịch sử đổi mô hình đang dùng + quay lại phiên bản cũ
function SelectionHistory({ items, runs, isAdmin, onRevert }: {
  items: ModelSelectionInfo[]; runs: ModelRunInfo[]; isAdmin: boolean; onRevert: (r: { id: number; run_code: string; task: string }) => void
}) {
  const current = new Set(runs.filter((r) => r.selected).map((r) => r.id))
  return (
    <Card title="Lịch sử đổi mô hình đang dùng" size="small">
      <Table<ModelSelectionInfo> rowKey="id" size="small" dataSource={items} pagination={{ pageSize: 10, hideOnSinglePage: true }} scroll={{ x: true }}
        columns={[
          { title: 'Thời gian', dataIndex: 'created_at', render: fmtTime },
          { title: 'Bài toán', dataIndex: 'task', render: (v: string) => TASK_LABEL[v] ?? v },
          { title: 'Chuyển sang', dataIndex: 'run_code', render: (v: string, r) => <Space direction="vertical" size={0}><Text code>{v}</Text>
            <Text type="secondary" style={{ fontSize: 12 }}>{r.model_name}{r.f1_social != null && ` · F1 MXH ${pct(r.f1_social)}`}</Text></Space> },
          { title: 'Từ phiên bản', dataIndex: 'previous_run_code', render: (v: string | null) => (v ? <Text code>{v}</Text> : '-') },
          { title: 'Chế độ', dataIndex: 'mode', render: (v: string, r) => (v === 'auto' ? <Tag color="green">tự động</Tag> : <Tag color="orange">tay · {r.by}</Tag>) },
          { title: 'Lý do', dataIndex: 'reason' },
          ...(isAdmin ? [{ title: '', render: (_: unknown, r: ModelSelectionInfo) => (current.has(r.run_id) ? <Tag color="green">đang dùng</Tag>
            : !r.still_valid ? <Text type="secondary">không còn qua kiểm định</Text> : (
              <Popconfirm title={`Quay lại ${r.run_code}? (sẽ ghim tay)`} onConfirm={() => onRevert({ id: r.run_id, run_code: r.run_code, task: r.task })}
                okText="Quay lại" cancelText="Hủy">
                <Button size="small">Quay lại</Button>
              </Popconfirm>)) }] : []),
        ]} />
    </Card>
  )
}

// Thực nghiệm bổ sung (python -m experiments.<tên>): đầu độc dữ liệu, độ bền, DP-SGD, gom chủ đề, LLM, hiệu năng
const ORDER = ['robustness', 'llm', 'topics_eval', 'dp', 'poisoning', 'perf']
function Experiments() {
  const [items, setItems] = useState<ExperimentInfo[] | null>(null)
  useEffect(() => { api.experiments().then(setItems).catch(() => setItems([])) }, [])
  if (!items) return <Spin />
  if (!items.length) return null
  const sorted = [...items].sort((a, b) => ORDER.indexOf(a.name) - ORDER.indexOf(b.name))
  return (
    <Card title="Thực nghiệm bổ sung" size="small">
      <Collapse defaultActiveKey={[sorted[0].name]} items={sorted.map((e) => ({
        key: e.name,
        label: <Space wrap><b>{e.title}</b><Tag color="blue">{e.question}</Tag><Text type="secondary">{fmtTime(e.created_at)}</Text></Space>,
        children: (
          <Space direction="vertical" size={12} style={{ width: '100%' }}>
            <Paragraph type="secondary" style={{ margin: 0 }}>{e.description}</Paragraph>
            <Alert type="info" showIcon message="Kết quả chính" description={<ul style={{ margin: 0, paddingLeft: 18 }}>{e.findings.map((f) => <li key={f}>{f}</li>)}</ul>} />
            {e.tables.map((t) => (
              <Table key={t.title} size="small" pagination={false} title={() => t.title} scroll={{ x: true }}
                rowKey={(_, i) => String(i)} dataSource={t.rows}
                columns={t.columns.map((c) => ({ title: c, dataIndex: c, render: (v: unknown) => (v === null || v === undefined ? '—' : String(v)) }))} />
            ))}
            <Text type="secondary" style={{ fontSize: 12 }}>Môi trường: {Object.entries(e.env).map(([k, v]) => `${k} ${v}`).join(' · ')}</Text>
          </Space>
        ),
      }))} />
    </Card>
  )
}

function RunDetail({ r }: { r: ModelRunInfo }) {
  const { labels, matrix } = r.confusion
  const history = (r.params.history as { epoch: number; loss: number; val_f1_macro: number }[] | undefined) ?? []
  return (
    <Space direction="vertical" size={12} style={{ width: '100%' }}>
      <Table size="small" pagination={false} rowKey="label" title={() => 'Chỉ số theo lớp (tập test)'}
        dataSource={Object.entries(r.per_class).map(([label, m]) => ({ label, ...m }))}
        columns={[
          { title: 'Nhãn', dataIndex: 'label' }, { title: 'Precision', dataIndex: 'precision', render: pct },
          { title: 'Recall', dataIndex: 'recall', render: pct }, { title: 'F1', dataIndex: 'f1', render: pct }, { title: 'Số mẫu', dataIndex: 'support' },
        ]} />
      <div>
        <Text type="secondary">Ma trận nhầm lẫn (hàng = nhãn thật, cột = dự đoán)</Text>
        <table style={{ borderCollapse: 'collapse', marginTop: 6, fontSize: 12 }}>
          <thead><tr><th />{labels.map((l) => <th key={l} style={{ padding: '2px 8px' }}>{l}</th>)}</tr></thead>
          <tbody>{matrix.map((row, i) => {
            const rowSum = row.reduce((a, b) => a + b, 0) || 1
            return <tr key={labels[i]}><th style={{ textAlign: 'right', padding: '2px 8px' }}>{labels[i]}</th>
              {row.map((v, j) => <td key={j} style={{ padding: '2px 8px', textAlign: 'right', background: `rgba(37,99,235,${(v / rowSum) * 0.6})`, color: v / rowSum > 0.5 ? '#fff' : undefined }}>{v}</td>)}</tr>
          })}</tbody>
        </table>
      </div>
      <Descriptions size="small" column={{ xs: 1, md: 2 }} bordered
        items={[
          { key: 'code', label: 'Mã lần chạy', children: <Text code>{r.run_code}</Text> },
          { key: 'ds', label: 'Dữ liệu', children: `${r.dataset} · phiên bản ${r.dataset_version}` },
          ...Object.entries(r.params).filter(([k]) => k !== 'history').map(([k, v]) => ({ key: k, label: k, children: String(v) })),
          ...(history.length ? [{ key: 'h', label: 'Theo epoch', children: history.map((h) => `#${h.epoch}: loss ${h.loss}, val F1 ${pct(h.val_f1_macro)}`).join(' · ') }] : []),
        ]} />
    </Space>
  )
}
