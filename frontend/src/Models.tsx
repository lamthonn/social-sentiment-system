// Danh sách model (menu 1). (Nam, T-58) Chia tab theo bài toán, bảng cha-con theo họ mô hình (nhiều phiên bản),
// bộ lọc + phân trang (DataTable), xem chi tiết bằng modal (icon mắt), lịch sử đổi mô hình trong modal,
// thực nghiệm bổ sung ở tab riêng, đóng gói / đẩy mô hình ở khung trên cùng.
import { useEffect, useMemo, useState } from 'react'
import { Alert, Button, Card, Col, Descriptions, Empty, List, Modal, Popconfirm, Row, Space, Spin, Statistic, Tabs, Tag, Typography, message } from 'antd'
import { CaretDownOutlined, CaretRightOutlined, CheckCircleTwoTone, CloseCircleTwoTone, ExperimentOutlined, HistoryOutlined } from '@ant-design/icons'
import { api, modelApi, type ExperimentInfo, type ModelRunInfo, type ModelSelectionInfo } from './api'
import DataTable, { textMatch, viewColumn, type FilterValues } from './DataTable'
import ModelTransfer from './ModelImport'
import { InfoDescriptions } from './RunInfo'
import { TASK_LABEL, fmtTime, pct } from './ui'

const { Text, Paragraph, Title } = Typography
type Task = 'sentiment' | 'emotion'

export default function Models({ isAdmin }: { isAdmin: boolean }) {
  const [runs, setRuns] = useState<ModelRunInfo[] | null>(null)
  const [history, setHistory] = useState<ModelSelectionInfo[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [detail, setDetail] = useState<ModelRunInfo | null>(null)
  const [historyTask, setHistoryTask] = useState<Task | null>(null)

  const load = () => {
    api.modelRuns().then(setRuns).catch((e) => setError(e.message))
    modelApi.selections().then(setHistory).catch(() => setHistory(null))  // viewer không có quyền xem lịch sử -> ẩn nút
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
      {isAdmin && <ModelTransfer runs={runs} onDone={load} />}
      <Tabs items={[
        ...(['sentiment', 'emotion'] as const).map((task) => ({
          key: task, label: TASK_LABEL[task],
          children: <TaskPanel task={task} runs={runs.filter((r) => r.task === task)} isAdmin={isAdmin}
            hasHistory={history !== null} onHistory={() => setHistoryTask(task)} onView={setDetail} onChoose={choose} onAuto={backToAuto} />,
        })),
        { key: 'experiments', label: <span><ExperimentOutlined /> Thực nghiệm khoa học</span>, children: <Experiments /> },
      ]} />
      <RunDetailModal run={detail} onClose={() => setDetail(null)} />
      <HistoryModal task={historyTask} items={history ?? []} runs={runs} isAdmin={isAdmin} onClose={() => setHistoryTask(null)}
        onRevert={(r) => { setHistoryTask(null); choose(r) }} />
    </Space>
  )
}

// ---------- Bảng mô hình của một bài toán: cha = họ mô hình, con = các phiên bản ----------

type Family = { model_key: string; name: string; runs: ModelRunInfo[]; latest: ModelRunInfo; selected?: ModelRunInfo; bestSocial: number | null; bestF1: number }
type RunRow = { key: string; run?: ModelRunInfo; family?: Family; child?: boolean; children?: RunRow[] }

const dataLabel = (d: string) => (d.includes('+social') ? 'UIT + MXH' : 'UIT')
const trainTime = (v: number) => (v >= 120 ? `${Math.round(v / 60)} phút` : `${Math.round(v)} giây`)
const validationTag = (v: ModelRunInfo['validation']) => (v == null ? <Tag>chưa chấm</Tag>
  : v.passed ? <Tag color="blue">đạt</Tag>
  : <Tag color="red" title={Object.entries(v.checks).filter(([, c]) => !c.ok).map(([k]) => CHECK_LABEL[k] ?? k).join(', ')}>không đạt</Tag>)

function TaskPanel({ task, runs, isAdmin, hasHistory, onHistory, onView, onChoose, onAuto }: {
  task: Task; runs: ModelRunInfo[]; isAdmin: boolean; hasHistory: boolean; onHistory: () => void
  onView: (r: ModelRunInfo) => void; onChoose: (r: ModelRunInfo) => void; onAuto: (task: string) => void
}) {
  const [filters, setFilters] = useState<FilterValues>({})
  const cur = runs.find((r) => r.selected)
  const manual = cur && cur.selected_by !== 'auto'
  const best = Math.max(...runs.map((r) => r.f1_macro))
  const bestSocial = Math.max(...runs.map((r) => r.f1_social ?? -1))
  const families = useMemo(() => [...new Set(runs.map((r) => r.model_key))].map((k) => ({
    value: k, label: runs.filter((r) => r.model_key === k).sort((a, b) => b.created_at.localeCompare(a.created_at))[0].model_name,
  })), [runs])

  const rows = useMemo(() => {
    const f = filters
    const ok = runs.filter((r) => textMatch(f.q, r.run_code, r.model_name)
      && (!f.family || r.model_key === f.family)
      && (!f.data || (f.data === 'social') === r.dataset.includes('+social'))
      && (!f.validation || (f.validation === 'passed' ? r.validation?.passed : f.validation === 'failed' ? r.validation && !r.validation.passed : !r.validation))
      && (!f.selected || r.selected)
      && (!f.imported || !!r.params?.imported))
    const groups = new Map<string, ModelRunInfo[]>()
    ok.forEach((r) => groups.set(r.model_key, [...(groups.get(r.model_key) ?? []), r]))
    const out: RunRow[] = [...groups.entries()].map(([key, list]) => {
      const sorted = [...list].sort((a, b) => (b.version ?? 0) - (a.version ?? 0) || b.created_at.localeCompare(a.created_at))
      if (sorted.length === 1) return { key: `r${sorted[0].id}`, run: sorted[0] }
      const socials = sorted.map((r) => r.f1_social).filter((v): v is number => v != null)
      const fam: Family = { model_key: key, name: sorted[0].model_name, runs: sorted, latest: sorted[0], selected: sorted.find((r) => r.selected),
        bestSocial: socials.length ? Math.max(...socials) : null, bestF1: Math.max(...sorted.map((r) => r.f1_macro)) }
      return { key: `f${key}`, family: fam, children: sorted.map((r) => ({ key: `r${r.id}`, run: r, child: true })) }
    })
    const score = (r: RunRow) => (r.run ? (r.run.selected ? 9 : r.run.f1_social ?? -1) : (r.family!.selected ? 9 : r.family!.bestSocial ?? -1))
    return out.sort((a, b) => score(b) - score(a))
  }, [runs, filters])
  const openKeys = rows.filter((r) => r.family?.selected).map((r) => r.key)

  return (
    <Space direction="vertical" size={12} style={{ width: '100%' }}>
      <Card size="small">
        <Space wrap style={{ width: '100%', justifyContent: 'space-between' }}>
          <Space wrap>
            <Text type="secondary">Mô hình đang dùng:</Text>
            {cur ? <>
              <Text strong>{cur.model_name}</Text><Text code>{cur.run_code}</Text>
              {manual ? <Tag color="orange">ghim tay bởi {cur.selected_by}</Tag> : <Tag color="green">tự động (QD-12)</Tag>}
              {cur.f1_social != null && <Tag color="blue">F1 MXH {pct(cur.f1_social)}</Tag>}
            </> : <Tag>chưa có mô hình được chọn</Tag>}
          </Space>
          <Space wrap>
            {isAdmin && manual && (
              <Popconfirm title="Bỏ ghim? Hệ thống sẽ chọn phiên bản có F1 MXH cao nhất và tự đổi khi có phiên bản tốt hơn."
                onConfirm={() => onAuto(task)} okText="Về tự động" cancelText="Hủy">
                <Button size="small">Về chọn tự động</Button>
              </Popconfirm>
            )}
            {hasHistory && <Button size="small" icon={<HistoryOutlined />} onClick={onHistory}>Xem lịch sử đổi mô hình</Button>}
          </Space>
        </Space>
      </Card>

      <DataTable<RunRow>
        title={`Các lần huấn luyện (${runs.length})`} rowKey="key" dataSource={rows} unit="họ mô hình" scroll={{ x: 1250 }}
        description={<>Mỗi họ mô hình có nhiều phiên bản được gộp thành một dòng cha, bấm mũi tên để xem từng phiên bản. <b>F1 test UIT</b>: trên tập test của
          bộ dữ liệu gốc. <b>F1 MXH</b>: trên cùng một tập bình luận mạng xã hội cho mọi mô hình - tiêu chí chọn mô hình (QD-12); chỉ mô hình
          {' '}<Tag color="blue">đạt</Tag> kiểm định (artifact toàn vẹn, không hỏng lớp, bất biến với SĐT/URL) mới được chọn.</>}
        filterValues={filters} onFiltersChange={setFilters}
        filters={[
          { key: 'q', type: 'search', placeholder: 'Tìm mã / tên mô hình', width: 220 },
          { key: 'family', type: 'select', placeholder: 'Họ mô hình', options: families, width: 220 },
          { key: 'data', type: 'select', placeholder: 'Dữ liệu huấn luyện', options: [{ value: 'uit', label: 'UIT' }, { value: 'social', label: 'UIT + MXH' }] },
          { key: 'validation', type: 'select', placeholder: 'Kiểm định', options: [{ value: 'passed', label: 'Đạt' }, { value: 'failed', label: 'Không đạt' }, { value: 'none', label: 'Chưa chấm' }], width: 140 },
          { key: 'selected', type: 'checkbox', label: 'Đang dùng' },
          { key: 'imported', type: 'checkbox', label: 'Nhập từ máy khác' },
        ]}
        expandable={{
          defaultExpandedRowKeys: openKeys, indentSize: 24,
          // mũi tên mở họ mô hình (không dùng dấu "+": chi tiết xem bằng icon mắt ở cột cuối)
          expandIcon: ({ expanded, onExpand, record, expandable }) => (expandable
            ? <Button type="text" size="small" aria-label={expanded ? 'Thu gọn phiên bản' : 'Xem các phiên bản'} style={{ marginRight: 6 }}
                icon={expanded ? <CaretDownOutlined /> : <CaretRightOutlined />} onClick={(e) => onExpand(record, e)} />
            : <span style={{ display: 'inline-block', width: 30 }} />),
        }}
        columns={[
          { title: 'Mô hình', key: 'name', width: 340, render: (_: unknown, row) => {
            if (row.family) {
              const f = row.family
              return <Space direction="vertical" size={0}>
                <Space size={4} wrap><Text strong>{f.name}</Text><Tag>{f.runs.length} phiên bản</Tag>
                  {f.selected && <Tag color="green">đang dùng v{f.selected.version}</Tag>}</Space>
                <Text type="secondary" style={{ fontSize: 12 }}>{f.model_key} · mới nhất {fmtTime(f.latest.created_at)}</Text>
              </Space>
            }
            const r = row.run!
            return <Space direction="vertical" size={0}>
              <Space size={4} wrap>{row.child ? <Text>Phiên bản {r.version ?? '?'}</Text> : <Text strong>{r.model_name}</Text>}
                {r.selected && <Tag color="green">đang dùng</Tag>}
                {r.params?.imported ? <Tag color="purple">nhập từ máy khác</Tag> : null}</Space>
              <Text type="secondary" style={{ fontSize: 12 }}>{r.run_code}</Text>
            </Space>
          } },
          { title: 'Phiên bản', key: 'version', align: 'center', width: 90, render: (_: unknown, row) => (row.family
            ? <Text type="secondary">v{Math.min(...row.family.runs.map((r) => r.version ?? 0))}–v{row.family.latest.version}</Text>
            : row.run!.version == null ? '—' : <Tag>v{row.run!.version}</Tag>) },
          { title: 'Dữ liệu huấn luyện', key: 'data', width: 130, render: (_: unknown, row) => (row.run ? dataLabel(row.run.dataset)
            : [...new Set(row.family!.runs.map((r) => dataLabel(r.dataset)))].join(', ')) },
          { title: 'Accuracy', key: 'acc', align: 'right', render: (_: unknown, row) => (row.run ? pct(row.run.accuracy) : '') },
          { title: 'F1 test UIT', key: 'f1', align: 'right', render: (_: unknown, row) => (row.run
            ? <Text strong={row.run.f1_macro === best}>{pct(row.run.f1_macro)}</Text>
            : <Text type="secondary">cao nhất {pct(row.family!.bestF1)}</Text>) },
          { title: 'F1 MXH', key: 'f1s', align: 'right', render: (_: unknown, row) => {
            const v = row.run ? row.run.f1_social : row.family!.bestSocial
            if (v == null) return '—'
            return row.run ? <Text strong={v === bestSocial}>{pct(v)}</Text> : <Text type="secondary">cao nhất {pct(v)}</Text>
          } },
          { title: 'Kiểm định', key: 'val', render: (_: unknown, row) => (row.run ? validationTag(row.run.validation)
            : <Text type="secondary">{row.family!.runs.filter((r) => r.validation?.passed).length}/{row.family!.runs.length} đạt</Text>) },
          { title: 'Thời gian huấn luyện', key: 'time', align: 'right', width: 110, render: (_: unknown, row) => (row.run ? trainTime(row.run.train_seconds) : '') },
          { title: 'Ngày chạy', key: 'date', width: 170, render: (_: unknown, row) => (row.run ? fmtTime(row.run.created_at) : '') },
          viewColumn<RunRow>((row) => onView(row.run!), {
            tip: 'Xem chi tiết mô hình',
            hidden: (row) => !row.run,  // dòng cha (họ mô hình) không có chi tiết riêng
            extra: (row) => (isAdmin && row.run && !row.run.selected && row.run.validation?.passed ? (
              <Popconfirm title="Dùng mô hình này để gán nhãn dữ liệu mới?" onConfirm={() => onChoose(row.run!)} okText="Chọn" cancelText="Hủy">
                <Button size="small">Chọn dùng</Button>
              </Popconfirm>
            ) : null),
          }),
        ]}
      />
    </Space>
  )
}

// ---------- Chi tiết một lần huấn luyện ----------

const CHECK_LABEL: Record<string, string> = {
  integrity: 'Artifact toàn vẹn (mã băm khớp)', beats_majority: 'Vượt mốc đoán lớp đa số (test UIT)', no_dead_class: 'Không có lớp "chết" (F1 lớp kém nhất đủ cao)',
  social_beats_majority: 'Vượt mốc đoán lớp đa số (tập MXH)', invariance: 'Bất biến khi thêm SĐT / URL / @tên',
}
const PARAM_LABEL: Record<string, string> = {
  epochs: 'Số epoch', lr: 'Tốc độ học', learning_rate: 'Tốc độ học', batch_size: 'Batch size', max_len: 'Độ dài tối đa (token)',
  members: 'Mô hình thành viên', weights: 'Trọng số', pretrained: 'Mô hình nền', word_segment: 'Tách từ', tokenizer: 'Tokenizer',
  C: 'Hệ số C', ngram_range: 'N-gram', max_features: 'Số đặc trưng tối đa', extra: 'Dữ liệu thêm', device: 'Thiết bị', seed: 'Seed',
  imported: 'Nhập từ máy khác', class_weight: 'Trọng số lớp', unk_ratio: 'Tỷ lệ <unk>',
}

function RunDetailModal({ run, onClose }: { run: ModelRunInfo | null; onClose: () => void }) {
  return (
    <Modal open={!!run} onCancel={onClose} footer={null} width={980} destroyOnHidden
      title={run ? <Space wrap>{run.model_name}<Tag>v{run.version ?? '?'}</Tag>{run.selected && <Tag color="green">đang dùng</Tag>}</Space> : ''}>
      {run && <RunDetail r={run} />}
    </Modal>
  )
}

function RunDetail({ r }: { r: ModelRunInfo }) {
  const { labels, matrix } = r.confusion
  const history = (r.params.history as { epoch: number; loss: number; val_f1_macro: number }[] | undefined) ?? []
  const imported = r.params.imported as Record<string, unknown> | undefined
  const params = Object.fromEntries(Object.entries(r.params).filter(([k]) => k !== 'history' && k !== 'imported')
    .map(([k, v]) => [PARAM_LABEL[k] ?? k, v]))
  const v = r.validation
  return (
    <Tabs items={[
      { key: 'overview', label: 'Tổng quan', children: (
        <Space direction="vertical" size={16} style={{ width: '100%' }}>
          <Row gutter={[12, 12]}>
            {([['Accuracy', r.accuracy], ['F1 test UIT', r.f1_macro], ['Precision', r.precision_macro], ['Recall', r.recall_macro], ['F1 MXH', r.f1_social]] as const).map(([t, x]) => (
              <Col key={t} xs={12} md={Math.floor(24 / 5)} style={{ flex: 1 }}><Card size="small"><Statistic title={t} value={x == null ? '—' : (x * 100).toFixed(1)} suffix={x == null ? '' : '%'} /></Card></Col>
            ))}
          </Row>
          <Descriptions size="small" bordered column={{ xs: 1, md: 2 }} items={[
            { key: 'code', label: 'Mã lần huấn luyện', children: <Text code copyable>{r.run_code}</Text> },
            { key: 'task', label: 'Bài toán', children: TASK_LABEL[r.task] },
            { key: 'ds', label: 'Dữ liệu huấn luyện', children: `${dataLabel(r.dataset)} (${r.dataset}) · phiên bản ${r.dataset_version}` },
            { key: 'at', label: 'Ngày chạy', children: fmtTime(r.created_at) },
            { key: 'time', label: 'Thời gian huấn luyện', children: trainTime(r.train_seconds) },
            { key: 'sel', label: 'Trạng thái', children: r.selected ? <Tag color="green">đang dùng ({r.selected_by === 'auto' ? 'tự động' : `ghim bởi ${r.selected_by}`})</Tag> : <Tag>không dùng</Tag> },
            { key: 'seal', label: 'Niêm phong artifact', children: r.sealed ? <Tag color="green">đã niêm phong (SHA-256)</Tag> : <Tag color="orange">chưa niêm phong</Tag> },
            ...(imported ? [{ key: 'imp', label: 'Nhập từ máy khác', children: <Space direction="vertical" size={0}>
              <Text>Lúc {fmtTime(String(imported.at ?? ''))}, bởi {String(imported.by ?? '—')}</Text>
              <Text type="secondary">Huấn luyện ở máy nguồn lúc {fmtTime(String(imported.source_created_at ?? ''))}</Text>
            </Space> }] : []),
          ]} />
          <Card size="small" title={<Space>Cổng kiểm định {v == null ? <Tag>chưa chấm</Tag> : v.passed ? <Tag color="blue">đạt</Tag> : <Tag color="red">không đạt</Tag>}</Space>}>
            {v == null ? <Text type="secondary">Chưa chấm - chạy "Chấm lại tất cả mô hình" ở mục Training hoặc <Text code>python -m pipeline assess</Text>.</Text> : (
              <Space direction="vertical" style={{ width: '100%' }}>
                <List size="small" dataSource={Object.entries(v.checks)} renderItem={([k, c]) => (
                  <List.Item>
                    <Space>{c.ok ? <CheckCircleTwoTone twoToneColor="#16a34a" /> : <CloseCircleTwoTone twoToneColor="#dc2626" />}
                      <Text>{CHECK_LABEL[k] ?? k}</Text></Space>
                    <Text type="secondary" style={{ fontSize: 12 }}>
                      {Object.entries(c).filter(([x]) => x !== 'ok').map(([x, y]) => `${x}: ${typeof y === 'number' ? y.toFixed(3) : String(y)}`).join(' · ')}
                    </Text>
                  </List.Item>
                )} />
                {v.social && <Alert type={v.social.synthetic ? 'warning' : 'info'} showIcon
                  message={`Tập MXH: ${v.social.n} bài · F1 ${pct(v.social.f1_macro)} · Accuracy ${pct(v.social.accuracy)} · mốc lớp đa số ${pct(v.social.majority_f1)}`}
                  description={v.social.synthetic ? 'Tập MXH hiện là dữ liệu GIẢ LẬP (DS-05) - thay bằng nhãn thật (T-16) rồi chấm lại.' : undefined} />}
              </Space>
            )}
          </Card>
        </Space>
      ) },
      { key: 'classes', label: 'Theo lớp & ma trận nhầm lẫn', children: (
        <Space direction="vertical" size={16} style={{ width: '100%' }}>
          <DataTable bordered={false} size="small" rowKey="label" title="Chỉ số theo lớp (tập test UIT)"
            dataSource={Object.entries(r.per_class).map(([label, m]) => ({ label, ...m }))}
            columns={[
              { title: 'Nhãn', dataIndex: 'label' }, { title: 'Precision', dataIndex: 'precision', align: 'right', render: pct },
              { title: 'Recall', dataIndex: 'recall', align: 'right', render: pct }, { title: 'F1', dataIndex: 'f1', align: 'right', render: pct },
              { title: 'Số mẫu', dataIndex: 'support', align: 'right' },
            ]} />
          <div>
            <Text strong>Ma trận nhầm lẫn</Text> <Text type="secondary">(hàng = nhãn thật, cột = dự đoán; màu = tỷ lệ theo hàng)</Text>
            <div style={{ overflowX: 'auto' }}>
              <table style={{ borderCollapse: 'collapse', marginTop: 8, fontSize: 12 }}>
                <thead><tr><th />{labels.map((l) => <th key={l} style={{ padding: '4px 10px' }}>{l}</th>)}</tr></thead>
                <tbody>{matrix.map((row, i) => {
                  const rowSum = row.reduce((a, b) => a + b, 0) || 1
                  return <tr key={labels[i]}><th style={{ textAlign: 'right', padding: '4px 10px' }}>{labels[i]}</th>
                    {row.map((x, j) => <td key={j} title={`${((x / rowSum) * 100).toFixed(1)}%`} style={{ padding: '4px 10px', textAlign: 'right', border: '1px solid #f0f0f0',
                      background: `rgba(37,99,235,${(x / rowSum) * 0.7})`, color: x / rowSum > 0.5 ? '#fff' : undefined, fontWeight: i === j ? 600 : undefined }}>{x}</td>)}</tr>
                })}</tbody>
              </table>
            </div>
          </div>
        </Space>
      ) },
      { key: 'params', label: 'Tham số huấn luyện', children: (
        <Space direction="vertical" size={16} style={{ width: '100%' }}>
          <InfoDescriptions info={params} />
          {history.length > 0 && (
            <DataTable bordered={false} size="small" rowKey="epoch" title="Quá trình huấn luyện theo epoch" dataSource={history}
              columns={[
                { title: 'Epoch', dataIndex: 'epoch' }, { title: 'Loss', dataIndex: 'loss', align: 'right', render: (x: number) => x?.toFixed(4) },
                { title: 'F1 validation', dataIndex: 'val_f1_macro', align: 'right', render: pct },
              ]} />
          )}
        </Space>
      ) },
    ]} />
  )
}

// ---------- Lịch sử đổi mô hình đang dùng (modal) ----------

function HistoryModal({ task, items, runs, isAdmin, onRevert, onClose }: {
  task: Task | null; items: ModelSelectionInfo[]; runs: ModelRunInfo[]; isAdmin: boolean
  onRevert: (r: { id: number; run_code: string; task: string }) => void; onClose: () => void
}) {
  const current = new Set(runs.filter((r) => r.selected).map((r) => r.id))
  return (
    <Modal open={!!task} onCancel={onClose} footer={null} width={1100} destroyOnHidden
      title={task ? `Lịch sử đổi mô hình đang dùng · ${TASK_LABEL[task]}` : ''}>
      <DataTable<ModelSelectionInfo> bordered={false} rowKey="id" size="small" unit="lần đổi"
        dataSource={items.filter((x) => x.task === task)}
        filters={[
          { key: 'q', type: 'search', placeholder: 'Tìm mã mô hình / lý do', width: 240 },
          { key: 'mode', type: 'select', placeholder: 'Chế độ', options: [{ value: 'auto', label: 'Tự động' }, { value: 'manual', label: 'Chọn tay' }], width: 140 },
        ]}
        match={(r, f) => textMatch(f.q, r.run_code, r.previous_run_code, r.reason) && (!f.mode || r.mode === f.mode)}
        columns={[
          { title: 'Thời gian', dataIndex: 'created_at', render: fmtTime },
          { title: 'Chuyển sang', dataIndex: 'run_code', render: (v: string, r) => <Space direction="vertical" size={0}><Text code>{v}</Text>
            <Text type="secondary" style={{ fontSize: 12 }}>{r.model_name}{r.f1_social != null && ` · F1 MXH ${pct(r.f1_social)}`}</Text></Space> },
          { title: 'Từ phiên bản', dataIndex: 'previous_run_code', render: (v: string | null) => (v ? <Text code>{v}</Text> : '—') },
          { title: 'Chế độ', dataIndex: 'mode', render: (v: string, r) => (v === 'auto' ? <Tag color="green">tự động</Tag> : <Tag color="orange">tay · {r.by}</Tag>) },
          { title: 'Lý do', dataIndex: 'reason', render: (v: string | null) => v ?? '—' },
          ...(isAdmin ? [{ title: '', key: 'act', fixed: 'right' as const, render: (_: unknown, r: ModelSelectionInfo) => (current.has(r.run_id) ? <Tag color="green">đang dùng</Tag>
            : !r.still_valid ? <Text type="secondary">không còn qua kiểm định</Text> : (
              <Popconfirm title={`Quay lại ${r.run_code}? (sẽ ghim tay)`} onConfirm={() => onRevert({ id: r.run_id, run_code: r.run_code, task: r.task })}
                okText="Quay lại" cancelText="Hủy">
                <Button size="small">Quay lại</Button>
              </Popconfirm>)) }] : []),
        ]} />
    </Modal>
  )
}

// ---------- Thực nghiệm khoa học (python -m experiments.<tên>) ----------

const fmtCell = (v: unknown) => {
  if (v === null || v === undefined || v === '') return '—'
  if (typeof v === 'number') return Number.isInteger(v) ? v.toLocaleString('vi-VN') : (Math.abs(v) < 10 ? v.toFixed(4) : v.toFixed(2))
  if (typeof v === 'boolean') return v ? 'Có' : 'Không'
  return String(v)
}

function Experiments() {
  const [items, setItems] = useState<ExperimentInfo[] | null>(null)
  const [active, setActive] = useState<string | null>(null)
  useEffect(() => { api.experiments().then((x) => { setItems(x); setActive(x.length ? sortExp(x)[0].name : null) }).catch(() => setItems([])) }, [])
  if (!items) return <Spin />
  if (!items.length) return <Empty description={<>Chưa có thực nghiệm nào. Chạy <Text code>python -m experiments.&lt;tên&gt;</Text> (VD: robustness, domain_eval, dp).</>} />
  const sorted = sortExp(items)
  const e = sorted.find((x) => x.name === active) ?? sorted[0]
  return (
    <Row gutter={16}>
      <Col xs={24} lg={7}>
        <Card size="small" title={`Thực nghiệm (${items.length})`} styles={{ body: { padding: 0 } }}>
          <List size="small" dataSource={sorted} renderItem={(x) => (
            <List.Item onClick={() => setActive(x.name)} style={{ cursor: 'pointer', padding: '10px 16px', background: x.name === e.name ? '#e6f4ff' : undefined }}>
              <Space direction="vertical" size={2}>
                <Text strong={x.name === e.name}>{x.title}</Text>
                <Text type="secondary" style={{ fontSize: 12 }}>{x.question}</Text>
              </Space>
            </List.Item>
          )} />
        </Card>
      </Col>
      <Col xs={24} lg={17}>
        <Card size="small">
          <Space direction="vertical" size={16} style={{ width: '100%' }}>
            <div>
              <Title level={5} style={{ margin: 0 }}>{e.title}</Title>
              <Text type="secondary" style={{ fontSize: 12 }}>Chạy lúc {fmtTime(e.created_at)} · <Text code>python -m experiments.{e.name}</Text></Text>
            </div>
            <Descriptions size="small" bordered column={1} styles={{ label: { width: 170 } }} items={[
              { key: 'q', label: 'Câu hỏi nghiên cứu', children: <Text strong>{e.question}</Text> },
              { key: 'm', label: 'Phương pháp', children: <Paragraph style={{ margin: 0 }}>{e.description}</Paragraph> },
            ]} />
            <Alert type="success" showIcon message="Kết quả chính" description={
              <ol style={{ margin: 0, paddingLeft: 18 }}>{e.findings.map((f) => <li key={f} style={{ marginBottom: 4 }}>{f}</li>)}</ol>} />
            {e.tables.map((t, ti) => {
              // hàng có thể là object {cột: giá trị} hoặc mảng theo thứ tự cột
              const rows: Record<string, unknown>[] = t.rows.map((row, i) => ({
                ...(Array.isArray(row) ? Object.fromEntries(t.columns.map((c, j) => [c, (row as unknown[])[j]])) : row), __k: i,
              }))
              return (
                <DataTable key={`${ti}-${t.title}`} bordered={false} size="small" title={`Bảng ${ti + 1}. ${t.title}`} rowKey="__k" dataSource={rows}
                  filters={rows.length > 10 ? [{ key: 'q', type: 'search', placeholder: 'Tìm trong bảng', width: 220 }] : undefined}
                  match={(row, f) => textMatch(f.q, ...t.columns.map((c) => String(row[c] ?? '')))}
                  columns={t.columns.map((c) => ({ title: c, dataIndex: c, render: fmtCell,
                    align: rows.some((row) => typeof row[c] === 'number') ? 'right' as const : undefined }))} />
              )
            })}
            <Descriptions size="small" title={<Text type="secondary" style={{ fontSize: 13 }}>Môi trường chạy</Text>} column={{ xs: 1, md: 2 }}
              items={Object.entries(e.env).map(([k, v]) => ({ key: k, label: k, children: v }))} />
          </Space>
        </Card>
      </Col>
    </Row>
  )
}

const sortExp = (items: ExperimentInfo[]) => [...items].sort((a, b) => a.question.localeCompare(b.question, 'vi', { numeric: true }) || a.title.localeCompare(b.title, 'vi'))
