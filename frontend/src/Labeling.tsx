// (Nam, T-16) Gán nhãn bình luận MXH thật: mỗi người gán độc lập, không thấy nhãn của mô hình hay của người khác.
import { useCallback, useEffect, useState } from 'react'
import {
  Alert, Button, Card, Checkbox, Descriptions, Form, InputNumber, Progress, Radio, Segmented, Select, Space, Statistic,
  Tabs, Tag, Typography, Upload, message,
} from 'antd'
import { api, labelingApi, type GoldResult, type LabelImportReport, type LabelNext, type LabelStats, type LabelTask, type LabelHistoryItem, type UserInfo } from './api'
import DataTable, { textMatch } from './DataTable'
import { EMOTION_COLOR, EmptyHint, SENTIMENT_COLOR, fmtTime, pct } from './ui'

const { Text, Paragraph } = Typography
const SKIP = 'Bỏ qua'
const TASKS: { label: string; value: LabelTask }[] = [{ label: 'Quan điểm 3 lớp', value: 'sentiment' }, { label: 'Cảm xúc 7 nhãn', value: 'emotion' }]
const color = (task: LabelTask, label: string) => (task === 'sentiment' ? SENTIMENT_COLOR : EMOTION_COLOR)[label]

// Landis & Koch (1977)
function kappaText(k: number | null) {
  if (k === null) return <Text type="secondary">—</Text>
  const [txt, c] = k < 0.2 ? ['kém', 'red'] : k < 0.4 ? ['yếu', 'volcano'] : k < 0.6 ? ['trung bình', 'gold'] : k < 0.8 ? ['khá', 'green'] : ['rất tốt', 'cyan']
  return <Space>{k.toFixed(3)}<Tag color={c}>{txt}</Tag></Space>
}

export default function Labeling({ isAdmin }: { isAdmin: boolean }) {
  const [task, setTask] = useState<LabelTask>('sentiment')
  return (
    <Space direction="vertical" size={16} style={{ width: '100%' }}>
      <Segmented value={task} onChange={(v) => setTask(v as LabelTask)} options={TASKS} />
      <Tabs items={[
        { key: 'label', label: 'Gán nhãn', children: <Annotate task={task} /> },
        { key: 'history', label: 'Nhãn của tôi', children: <History task={task} /> },
        { key: 'stats', label: 'Tiến độ & độ đồng thuận', children: <Stats task={task} /> },
        ...(isAdmin ? [{ key: 'admin', label: 'Quản lý', children: <Manage task={task} /> }] : []),
      ]} />
    </Space>
  )
}

function Annotate({ task }: { task: LabelTask }) {
  const [data, setData] = useState<LabelNext | null>(null)
  const [saving, setSaving] = useState(false)
  const load = useCallback(() => { labelingApi.next(task).then(setData).catch((e) => message.error(e.message)) }, [task])
  useEffect(() => { setData(null); load() }, [load])

  const choose = useCallback(async (label: string) => {
    if (!data?.item || saving) return
    setSaving(true)
    try { await labelingApi.submit(data.item.id, label); load() } catch (e) { message.error((e as Error).message) } finally { setSaving(false) }
  }, [data, saving, load])

  useEffect(() => { // phím tắt: 1..n chọn nhãn, 0 = bỏ qua
    const onKey = (e: KeyboardEvent) => {
      if (!data?.item || (e.target as HTMLElement)?.tagName === 'INPUT') return
      const labels = data.labels.filter((l) => l !== SKIP)
      if (e.key === '0') choose(SKIP)
      const i = Number(e.key) - 1
      if (i >= 0 && i < labels.length) choose(labels[i])
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [data, choose])

  if (!data) return <Card loading />
  const { progress } = data
  return (
    <Card>
      <Space direction="vertical" size={16} style={{ width: '100%' }}>
        <Space wrap>
          <Text>Phần của bạn: <b>{progress.done}</b> / {progress.total}</Text>
          <Progress percent={progress.total ? Math.round((100 * progress.done) / progress.total) : 0} size="small" style={{ width: 200 }} />
        </Space>
        {!data.item ? (
          <EmptyHint>
            {progress.total ? 'Bạn đã gán hết phần được giao.' : 'Chưa có đợt gán nhãn nào cho bạn.'}
            <br />Quản trị tạo đợt mới ở thẻ <b>Quản lý</b>.
          </EmptyHint>
        ) : (
          <>
            <Space>
              {data.item.category && <Tag>{data.item.category}</Tag>}
              {data.item.shared && <Tag color="blue">Phần chung (đo độ đồng thuận)</Tag>}
            </Space>
            {data.item.video_title && (
              <Text type="secondary">Video: {data.item.video_title}</Text>
            )}
            <Card style={{ background: '#fafafa' }}>
              <Paragraph style={{ fontSize: 17, marginBottom: 0, whiteSpace: 'pre-wrap' }}>{data.item.clean_text}</Paragraph>
            </Card>
            <Space wrap>
              {data.labels.filter((l) => l !== SKIP).map((l, i) => (
                <Button key={l} size="large" loading={saving} onClick={() => choose(l)} style={{ borderColor: color(task, l), color: color(task, l) }}>
                  {i + 1}. {l}
                </Button>
              ))}
              <Button size="large" onClick={() => choose(SKIP)} loading={saving}>0. {SKIP}</Button>
            </Space>
            <Text type="secondary">
              Gán theo cảm nhận của bạn, không đoán ý người khác. Không chắc thì chọn "{SKIP}" (không vào tập vàng).
              Văn bản đã che SĐT/email/@tên (xxsđt, xxemail, xxngườidùng). Phím tắt: 1–{data.labels.length - 1}, 0 = bỏ qua.
            </Text>
          </>
        )}
      </Space>
    </Card>
  )
}

function History({ task }: { task: LabelTask }) {
  const [rows, setRows] = useState<LabelHistoryItem[] | null>(null)
  const [labels, setLabels] = useState<string[]>([])
  const load = useCallback(() => {
    labelingApi.history(task).then(setRows).catch((e) => message.error(e.message))
    labelingApi.next(task).then((d) => setLabels(d.labels)).catch(() => {})
  }, [task])
  useEffect(() => { load() }, [load])
  const change = async (id: number, label: string) => {
    try { await labelingApi.submit(id, label); message.success('Đã sửa nhãn'); load() } catch (e) { message.error((e as Error).message) }
  }
  return (
    <Card>
      <DataTable<LabelHistoryItem> bordered={false} title="Nhãn bạn đã gán gần đây" rowKey="item_id" loading={!rows} dataSource={rows ?? []} size="small" unit="mục"
        filters={[{ key: 'q', type: 'search', placeholder: 'Tìm trong bình luận', width: 220 }, { key: 'label', type: 'select', placeholder: 'Nhãn', options: labels.map((l) => ({ value: l, label: l })), width: 160 }]}
        match={(r, f) => textMatch(f.q, r.clean_text) && (!f.label || r.label === f.label)}
        columns={[
          { title: 'Bình luận (đã che PII)', dataIndex: 'clean_text' },
          { title: 'Nhãn', dataIndex: 'label', width: 180, render: (v, r) => (
            <Select size="small" value={v} style={{ width: 160 }} onChange={(nv) => change(r.item_id, nv)} options={labels.map((l) => ({ value: l, label: l }))} />
          ) },
          { title: 'Lúc', dataIndex: 'updated_at', width: 170, render: fmtTime },
        ]} />
    </Card>
  )
}

function Stats({ task }: { task: LabelTask }) {
  const [st, setSt] = useState<LabelStats | null>(null)
  useEffect(() => { setSt(null); labelingApi.stats(task).then(setSt).catch((e) => message.error(e.message)) }, [task])
  if (!st) return <Card loading />
  return (
    <Space direction="vertical" size={16} style={{ width: '100%' }}>
      <Card>
        <Space size={48} wrap>
          <Statistic title="Mục cần gán" value={st.items} />
          <Statistic title="Phần chung" value={st.shared_items} />
          <Statistic title="Đã có nhãn thống nhất" value={st.gold} />
          <Statistic title="Mâu thuẫn" value={st.conflicts} valueStyle={st.conflicts ? { color: '#dc2626' } : undefined} />
        </Space>
        <div style={{ marginTop: 12 }}>
          {Object.entries(st.by_mode).map(([m, n]) => <Tag key={m}>{({ random: 'Ngẫu nhiên → test', active: 'Chủ động → train', import: 'Nhập CSV → train' } as Record<string, string>)[m] ?? m}: {n}</Tag>)}
          {Object.entries(st.gold_by_label).map(([l, n]) => <Tag key={l} color={color(task, l)}>{l}: {n}</Tag>)}
        </div>
      </Card>
      <Card size="small" title="Độ đồng thuận giữa người gán (Cohen's kappa, trên phần chung, bỏ mục 'Bỏ qua')">
        {!st.pairs.length ? <EmptyHint>Cần ít nhất 2 người cùng gán phần chung.</EmptyHint> : (
          <DataTable bordered={false} size="small" rowKey={(r) => `${r.a}-${r.b}`} dataSource={st.pairs} unit="cặp" columns={[
            { title: 'Người gán', render: (_, r) => `${r.a} – ${r.b}` },
            { title: 'Số mục chung', dataIndex: 'n', align: 'right' },
            { title: 'Tỉ lệ trùng', dataIndex: 'agreement', align: 'right', render: pct },
            { title: 'Kappa', dataIndex: 'kappa', render: kappaText },
          ]} />
        )}
        <Text type="secondary">Đề xuất: kappa ≥ 0,6 mới dùng nhãn để huấn luyện; thấp hơn thì thống nhất lại hướng dẫn gán nhãn.</Text>
      </Card>
      <Card size="small" title="Tiến độ từng người">
        <DataTable bordered={false} size="small" rowKey="username" dataSource={st.annotators} unit="người"
          filters={[{ key: 'q', type: 'search', placeholder: 'Tìm người gán', width: 200 }]} match={(r, f) => textMatch(f.q, r.username)} columns={[
          { title: 'Người gán', dataIndex: 'username' },
          { title: 'Đã gán', dataIndex: 'labeled', align: 'right' },
          { title: 'Bỏ qua', dataIndex: 'skipped', align: 'right' },
          { title: 'Còn lại', dataIndex: 'remaining', align: 'right' },
          { title: 'Nghi vấn', dataIndex: 'suspect', align: 'right', render: (v, r) => <span title="Mô hình chắc chắn ≥ 90% nhưng nhãn khác">{v} ({pct(r.suspect_ratio)})</span> },
        ]} />
        <Text type="secondary">"Nghi vấn": nhãn khác hẳn dự đoán mà mô hình chắc chắn ≥ 90%. Tỉ lệ cao bất thường ở một người là dấu hiệu gán ẩu hoặc đầu độc dữ liệu.</Text>
      </Card>
    </Space>
  )
}

function Manage({ task }: { task: LabelTask }) {
  const [users, setUsers] = useState<UserInfo[]>([])
  const [busy, setBusy] = useState(false)
  const [report, setReport] = useState<LabelImportReport | null>(null)
  const [gold, setGold] = useState<GoldResult | null>(null)
  const [install, setInstall] = useState(false)
  const [importUser, setImportUser] = useState<string>()
  const [form] = Form.useForm()
  useEffect(() => { api.users.list().then((u) => setUsers(u.filter((x) => x.is_active && x.role !== 'viewer'))).catch((e) => message.error(e.message)) }, [])
  const people = users.map((u) => ({ value: u.username, label: u.username }))

  const create = async () => {
    const v = await form.validateFields()
    setBusy(true)
    try {
      const r = await labelingApi.createBatch({ task, ...v, annotators: v.annotators ?? [] })
      message.success(`Đã tạo đợt ${r.batch}: ${r.items} câu`)
    } catch (e) { message.error((e as Error).message) } finally { setBusy(false) }
  }
  const upload = async (file: File) => {
    if (!importUser) { message.warning('Chọn người đã gán nhãn trong file'); return false }
    setBusy(true)
    try { setReport(await labelingApi.importCsv({ task, username: importUser, csv: await file.text() })) }
    catch (e) { message.error((e as Error).message) } finally { setBusy(false) }
    return false
  }
  const buildGold = async () => {
    setBusy(true)
    try { setGold(await labelingApi.gold(install)); message.success('Đã dựng tập vàng') }
    catch (e) { message.error((e as Error).message) } finally { setBusy(false) }
  }

  return (
    <Space direction="vertical" size={16} style={{ width: '100%' }}>
      <Card size="small" title="Tạo đợt gán nhãn">
        <Form form={form} layout="inline" initialValues={{ mode: 'random', n: 200, shared: 50 }}>
          <Form.Item name="mode" label="Cách chọn câu">
            <Radio.Group options={[{ value: 'random', label: 'Ngẫu nhiên (→ tập test)' }, { value: 'active', label: 'Mô hình phân vân nhất (→ train)' }]} />
          </Form.Item>
          <Form.Item name="n" label="Số câu" rules={[{ required: true }]}><InputNumber min={1} max={2000} /></Form.Item>
          <Form.Item name="shared" label="Phần chung"><InputNumber min={0} max={2000} /></Form.Item>
          <Form.Item name="annotators" label="Người gán"><Select mode="multiple" style={{ minWidth: 220 }} options={people} placeholder="Bỏ trống = ai cũng gán" /></Form.Item>
          <Form.Item><Button type="primary" onClick={create} loading={busy}>Tạo đợt</Button></Form.Item>
        </Form>
        <Paragraph type="secondary" style={{ marginTop: 12, marginBottom: 0 }}>
          Tập test phải lấy <b>ngẫu nhiên</b> và gán một lần (đề xuất ≥ 300 câu); câu "phân vân" toàn câu khó nên chỉ dùng để huấn luyện.
          Phần chung: mọi người cùng gán để đo kappa (đề xuất 200 câu); phần còn lại chia đều cho những người được chọn.
          Chỉ lấy bình luận thu thập thật (không lấy dữ liệu giả lập), đã che dữ liệu cá nhân.
        </Paragraph>
      </Card>
      <Card size="small" title="Nhập nhãn từ file CSV">
        <Space wrap>
          <Select placeholder="Người đã gán trong file" style={{ width: 220 }} options={people} value={importUser} onChange={setImportUser} />
          <Upload accept=".csv,text/csv" showUploadList={false} beforeUpload={upload}><Button loading={busy}>Chọn file CSV…</Button></Upload>
        </Space>
        <Paragraph type="secondary" style={{ marginTop: 8 }}>
          Cột bắt buộc <code>raw_post_id</code>, <code>label</code> (file xuất bởi <code>python -m pipeline label-queue</code>). File được kiểm định trước khi nhập:
          ≤ 5 MB, đúng cột, nhãn trong danh sách, chặn ô dạng công thức Excel, <code>clean_text</code> phải khớp CSDL, bình luận phải có thật.
        </Paragraph>
        {report && (
          <Descriptions size="small" column={1} bordered items={[
            { key: 'a', label: 'Số dòng', children: report.rows },
            { key: 'b', label: 'Đã nhập', children: <Text type="success">{report.accepted}</Text> },
            { key: 'c', label: 'Bỏ qua (chưa gán)', children: report.skipped_blank },
            { key: 'd', label: 'Bị từ chối', children: Object.entries(report.rejected).map(([k, n]) => <div key={k}><Text type="danger">{n}</Text> · {k}</div>) },
            ...(report.examples.length ? [{ key: 'e', label: 'Ví dụ (dòng: lý do)', children: report.examples.slice(0, 8).map(([l, r]) => <div key={`${l}${r}`}>{l}: {r}</div>) }] : []),
          ]} />
        )}
      </Card>
      <Card size="small" title="Dựng tập vàng MXH thật (cả 2 task)">
        <Space wrap>
          <Checkbox checked={install} onChange={(e) => setInstall(e.target.checked)}>Thay tập MXH giả lập đang dùng để chấm và chọn mô hình (có sao lưu)</Checkbox>
          <Button onClick={buildGold} loading={busy} danger={install}>Dựng tập vàng</Button>
        </Space>
        <Paragraph type="secondary" style={{ marginTop: 8, marginBottom: 0 }}>
          Chỉ lấy mục có nhãn thống nhất. Mẫu ngẫu nhiên → test, còn lại → train (10% validation). Sau khi thay tập: chạy bước <b>Chấm lại (assess --all)</b> ở trang Mô hình/Pipeline để chọn lại mô hình.
        </Paragraph>
        {gold && (
          <Space direction="vertical" style={{ marginTop: 12, width: '100%' }}>
            {gold.warnings.map((w) => <Alert key={w} type="warning" showIcon message={w} />)}
            {gold.installed && <Alert type="success" showIcon message={`Đã thay ${gold.installed.installed_to}`} description={`Sao lưu: ${gold.installed.backup ?? '—'}. Tiếp theo: ${gold.installed.next}`} />}
            <DataTable bordered={false} size="small" rowKey="split" dataSource={Object.entries(gold.splits).map(([split, v]) => ({ split, ...v }))} columns={[
              { title: 'Phần', dataIndex: 'split' },
              { title: 'Số câu', dataIndex: 'rows', align: 'right' },
              { title: 'Nhãn quan điểm', dataIndex: 'sentiment_labels', render: (v: Record<string, number>) => Object.entries(v).map(([l, n]) => `${l} ${n}`).join(', ') || '—' },
              { title: 'Nhãn cảm xúc', dataIndex: 'labels', render: (v: Record<string, number>) => Object.entries(v).map(([l, n]) => `${l} ${n}`).join(', ') || '—' },
            ]} />
          </Space>
        )}
      </Card>
    </Space>
  )
}
