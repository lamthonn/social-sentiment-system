// (Nam, T-56/T-57/T-58) Chuyển mô hình giữa các máy bằng gói .sssmodel đã ký (MODEL_SIGNING_KEY):
//  - Đóng gói: chọn mô hình -> server tạo gói trong data/exports/ -> tải gói về máy (T-58).
//  - Đẩy lên: chọn / kéo thả gói -> gửi theo từng phần (api.ts) -> server kiểm chữ ký, nhập nền, kiểm định, nạp thử.
import { useEffect, useMemo, useState } from 'react'
import { Alert, Button, Card, Checkbox, Descriptions, Modal, Popconfirm, Progress, Space, Spin, Tag, Typography, message } from 'antd'
import { CloudUploadOutlined, DownloadOutlined, InboxOutlined } from '@ant-design/icons'
import { exportApi, exportInfoApi, modelImportApi, type ExportDetail, type ExportInfo, type ExportRunInfo, type ModelRunInfo, type PipelineRunInfo } from './api'
import DataTable, { textMatch, viewColumn } from './DataTable'
import FileUploadModal, { fmtBytes } from './FileUploadModal'
import { TASK_LABEL, fmtTime, pct } from './ui'

const { Text, Paragraph } = Typography
const MAX_BUNDLE = 4 * 1024 ** 3  // = MAX_TOTAL_BYTES ở models/sentiment/bundle.py

type ImportInfo = {
  file?: string; imported?: string[]; skipped?: string[]; error?: string
  results?: Record<string, { passed: boolean; f1_social: number | null; f1_social_source: number | null; f1_social_scored_here: boolean }>
}

export default function ModelTransfer({ runs, onDone }: { runs: ModelRunInfo[]; onDone: () => void }) {
  const [uploadOpen, setUploadOpen] = useState(false)
  const [exportOpen, setExportOpen] = useState(false)
  const [selectAfter, setSelectAfter] = useState(false)
  const [last, setLast] = useState<PipelineRunInfo | null>(null)
  const [waiting, setWaiting] = useState(false)

  const refresh = () => modelImportApi.lastRun().then((r) => {
    const run = r.items[0] ?? null
    setLast(run)
    return run
  }).catch(() => null)

  useEffect(() => { refresh() }, [])
  useEffect(() => {  // đang nhập nền: hỏi lại mỗi 3 giây tới khi lượt nhập kết thúc
    if (!waiting) return
    const t = setInterval(async () => {
      const run = await refresh()
      if (run && run.status !== 'running') {
        setWaiting(false)
        if (run.status === 'success') { message.success('Đã nhập mô hình'); onDone() } else message.error('Nhập mô hình thất bại - xem chi tiết ở khung trên cùng')
      }
    }, 3000)
    return () => clearInterval(t)
  }, [waiting])

  const upload = async (file: File, onProgress: (p: number) => void, signal: AbortSignal) => {
    const r = await modelImportApi.upload(file, selectAfter, onProgress, signal)
    message.info(`Chữ ký hợp lệ. Đang nhập ${r.runs.join(', ')} (kiểm định + nạp thử có thể mất vài phút)`, 6)
    setWaiting(true)
    setTimeout(refresh, 1000)
  }

  const info = (last?.info && typeof last.info === 'object' ? last.info : {}) as ImportInfo
  return (
    <Card size="small" title="Chuyển mô hình giữa các máy (gói .sssmodel)"
      extra={<Space wrap>
        <Button icon={<InboxOutlined />} onClick={() => setExportOpen(true)}>Đóng gói mô hình</Button>
        <Button type="primary" icon={<CloudUploadOutlined />} loading={waiting} onClick={() => setUploadOpen(true)}>Đẩy mô hình lên</Button>
      </Space>}>
      <Paragraph type="secondary" style={{ margin: 0 }}>
        <b>Đóng gói</b> trên máy đã huấn luyện (có GPU) rồi tải gói về; <b>Đẩy lên</b> trên webapp của server để nhập gói đó.
        Gói được ký bằng <Text code>MODEL_SIGNING_KEY</Text> (phải giống nhau trong <Text code>.env</Text> của hai máy); server kiểm chữ ký trước
        khi giải nén, rồi chạy cổng kiểm định và nạp thử. Dòng lệnh tương đương: <Text code>python -m models.sentiment.bundle export --selected</Text> và{' '}
        <Text code>python -m models.sentiment.bundle push &lt;gói&gt; --url &lt;webapp&gt; --user &lt;admin&gt;</Text>.
      </Paragraph>
      {last && <LastImport last={last} info={info} />}

      <FileUploadModal open={uploadOpen} onClose={() => setUploadOpen(false)} title="Đẩy mô hình lên (gói .sssmodel)"
        accept={['.sssmodel']} maxBytes={MAX_BUNDLE} okText="Tải lên và nhập" onSubmit={upload}
        description="Gói được gửi thành từng phần nhỏ, 4 phần song song, lỗi mạng tự thử lại. Tạm dừng hoặc mất mạng: chọn lại đúng file đó để tải tiếp từ chỗ dừng.">
        <Checkbox checked={selectAfter} onChange={(e) => setSelectAfter(e.target.checked)}>Dùng luôn sau khi nhập (phải qua kiểm định)</Checkbox>
      </FileUploadModal>
      <ExportModal open={exportOpen} runs={runs} onClose={() => setExportOpen(false)} />
    </Card>
  )
}

function LastImport({ last, info }: { last: PipelineRunInfo; info: ImportInfo }) {
  return (
    <Alert style={{ marginTop: 12 }}
      type={last.status === 'success' ? 'success' : last.status === 'running' ? 'info' : 'error'} showIcon
      message={<Space wrap>
        <Text>Lượt nhập gần nhất ({fmtTime(last.started_at)}, bởi {last.triggered_by}):</Text>
        <Tag color={last.status === 'success' ? 'green' : last.status === 'running' ? 'blue' : 'red'}>
          {last.status === 'success' ? 'thành công' : last.status === 'running' ? 'đang nhập' : 'thất bại'}
        </Tag>
      </Space>}
      description={<Space direction="vertical" size={2}>
        {info.error && <Text type="danger">{info.error}</Text>}
        {(info.imported ?? []).map((c) => {
          const r = info.results?.[c]
          return <Text key={c}>
            <Text code>{c}</Text> {r?.passed ? <Tag color="blue">qua kiểm định</Tag> : <Tag color="red">không qua kiểm định</Tag>}
            {r && (r.f1_social_scored_here
              ? `F1 MXH chấm trên server: ${r.f1_social?.toFixed(3)} (máy gốc: ${r.f1_social_source?.toFixed(3) ?? '-'})`
              : `server chưa có tập MXH, giữ F1 MXH của máy gốc: ${r.f1_social_source?.toFixed(3) ?? '-'}`)}
          </Text>
        })}
        {(info.skipped ?? []).length > 0 && <Text type="secondary">Đã có sẵn, bỏ qua: {info.skipped!.join(', ')}</Text>}
      </Space>}
    />
  )
}

/** Chọn mô hình -> đóng gói -> tải gói về. Kèm danh sách các gói đã đóng. */
function ExportModal({ open, runs, onClose }: { open: boolean; runs: ModelRunInfo[]; onClose: () => void }) {
  const selectedCodes = useMemo(() => runs.filter((r) => r.selected).map((r) => r.run_code), [runs])
  const [codes, setCodes] = useState<string[]>([])
  const [busy, setBusy] = useState(false)
  const [files, setFiles] = useState<ExportInfo[] | null>(null)
  const [download, setDownload] = useState<{ name: string; percent: number } | null>(null)
  const [inspect, setInspect] = useState<string | null>(null)

  const loadFiles = () => exportApi.list().then(setFiles).catch((e) => { setFiles([]); message.error(e.message) })
  useEffect(() => {
    if (!open) return
    setCodes(selectedCodes)
    loadFiles()
  }, [open, selectedCodes])

  const pack = async () => {
    setBusy(true)
    try {
      const r = await exportApi.create(codes)
      const members = (r.runs ?? []).filter((c) => !(r.primary ?? []).includes(c))
      message.success(`Đã đóng gói ${r.name} (${fmtBytes(r.size)})${members.length ? ` - kèm ${members.length} mô hình thành viên của ensemble` : ''}`, 6)
      loadFiles()
    } catch (e) { message.error((e as Error).message, 8) } finally { setBusy(false) }
  }
  const save = async (name: string) => {
    setDownload({ name, percent: 0 })
    try {
      const ok = await exportApi.download(name, (percent) => setDownload({ name, percent }))
      if (ok) message.success(`Đã tải ${name}`)
    } catch (e) { message.error((e as Error).message) } finally { setDownload(null) }
  }
  const remove = async (name: string) => {
    try { await exportApi.remove(name); loadFiles() } catch (e) { message.error((e as Error).message) }
  }

  return (
    <Modal open={open} onCancel={busy ? undefined : onClose} closable={!busy} maskClosable={!busy} footer={null} width={1000}
      title="Đóng gói mô hình (.sssmodel)" destroyOnHidden>
      <Space direction="vertical" size={16} style={{ width: '100%' }}>
        <DataTable<ModelRunInfo>
          bordered={false} title="1. Chọn mô hình" rowKey="run_code" dataSource={runs} size="small" unit="mô hình"
          description={<>Mặc định chọn các mô hình đang dùng. Mô hình kết hợp (ensemble) tự kéo theo các mô hình thành viên.
            {codes.length > 0 && <> Đang chọn: {codes.map((c) => <Tag key={c} closable onClose={() => setCodes(codes.filter((x) => x !== c))}>{c}</Tag>)}</>}</>}
          rowSelection={{ selectedRowKeys: codes, onChange: (k) => setCodes(k as string[]) }}
          extra={<Space>
            <Button size="small" onClick={() => setCodes(selectedCodes)}>Chọn mô hình đang dùng</Button>
            <Button size="small" disabled={!codes.length} onClick={() => setCodes([])}>Bỏ chọn</Button>
            <Button type="primary" loading={busy} disabled={!codes.length} onClick={pack}>Đóng gói {codes.length ? `(${codes.length})` : ''}</Button>
          </Space>}
          filters={[
            { key: 'q', type: 'search', placeholder: 'Tìm mã / tên mô hình', width: 220 },
            { key: 'task', type: 'select', placeholder: 'Bài toán', options: Object.entries(TASK_LABEL).map(([value, label]) => ({ value, label })) },
            { key: 'selected', type: 'checkbox', label: 'Chỉ mô hình đang dùng' },
          ]}
          match={(r, f) => textMatch(f.q, r.run_code, r.model_name) && (!f.task || r.task === f.task) && (!f.selected || r.selected)}
          columns={[
            { title: 'Mô hình', dataIndex: 'model_name', render: (v: string, r) => <Space direction="vertical" size={0}>
              <Space size={4}>{v}{r.selected && <Tag color="green">đang dùng</Tag>}</Space>
              <Text type="secondary" style={{ fontSize: 12 }}>{r.run_code}</Text></Space> },
            { title: 'Bài toán', dataIndex: 'task', render: (v: string) => TASK_LABEL[v] },
            { title: 'Phiên bản', dataIndex: 'version', align: 'center', render: (v: number | null) => (v == null ? '—' : <Tag>v{v}</Tag>) },
            { title: 'F1 MXH', dataIndex: 'f1_social', align: 'right', render: (v: number | null) => (v == null ? '—' : v.toFixed(3)) },
            { title: 'Kiểm định', dataIndex: 'validation', render: (v: ModelRunInfo['validation']) => (v?.passed ? <Tag color="blue">đạt</Tag> : v ? <Tag color="red">không đạt</Tag> : <Tag>chưa chấm</Tag>) },
          ]} />
        {busy && <Alert type="info" showIcon message="Đang đóng gói: kiểm toàn vẹn, băm SHA-256 và ghi gói - gói ~1 GB mất khoảng nửa phút." />}

        <DataTable<ExportInfo>
          bordered={false} title="2. Gói đã đóng (data/exports/)" rowKey="name" dataSource={files ?? []} loading={!files} size="small" unit="gói" pageSize={5}
          description="Tải gói về rồi đẩy lên server ở nút Đẩy mô hình lên (hoặc lệnh push). Gói chứa toàn bộ mô hình - không gửi qua kênh công khai."
          filters={[{ key: 'q', type: 'search', placeholder: 'Tìm tên gói', width: 220 }]}
          match={(r, f) => textMatch(f.q, r.name)}
          columns={[
            { title: 'Tên gói', dataIndex: 'name', render: (v: string) => <Text code>{v}</Text> },
            { title: 'Dung lượng', dataIndex: 'size', align: 'right', render: fmtBytes },
            { title: 'Tạo lúc', dataIndex: 'created_at', render: fmtTime },
            viewColumn<ExportInfo>((r) => setInspect(r.name), {
              tip: 'Xem các mô hình trong gói',
              extra: (r) => (
                <Space>
                  {download?.name === r.name
                    ? <Progress type="circle" size={28} percent={download.percent} />
                    : <Button size="small" icon={<DownloadOutlined />} disabled={!!download} onClick={() => save(r.name)}>Tải về</Button>}
                  <Popconfirm title="Xóa gói này? (không ảnh hưởng mô hình)" okText="Xóa" cancelText="Hủy" onConfirm={() => remove(r.name)}>
                    <Button size="small" danger disabled={download?.name === r.name}>Xóa</Button>
                  </Popconfirm>
                </Space>
              ),
            }),
          ]} />
      </Space>
      <BundleContentModal name={inspect} onClose={() => setInspect(null)} />
    </Modal>
  )
}

const HERE: Record<ExportRunInfo['here'], { color: string; label: string; tip: string }> = {
  same: { color: 'green', label: 'máy này đã có', tip: 'Đúng bản này đã có trên máy này - nhập sẽ bỏ qua' },
  new: { color: 'blue', label: 'chưa có', tip: 'Máy này chưa có - nhập sẽ thêm mới' },
  conflict: { color: 'red', label: 'trùng mã, khác nội dung', tip: 'Máy này có cùng mã nhưng nội dung khác - nhập sẽ báo lỗi' },
}

/** (Nam, T-58) Xem trong gói có những mô hình nào (đọc bundle.json đã kiểm chữ ký, không giải nén). */
function BundleContentModal({ name, onClose }: { name: string | null; onClose: () => void }) {
  const [data, setData] = useState<ExportDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    setData(null); setError(null)
    if (name) exportInfoApi.get(name).then(setData).catch((e) => setError(e.message))
  }, [name])
  return (
    <Modal open={!!name} onCancel={onClose} footer={null} width={1050} destroyOnHidden title={<Space>Nội dung gói <Text code>{name}</Text></Space>}>
      {error ? <Alert type="error" showIcon message="Không đọc được gói" description={error} />
        : !data ? <Spin /> : (
        <Space direction="vertical" size={12} style={{ width: '100%' }}>
          <Descriptions size="small" column={{ xs: 1, md: 3 }} items={[
            { key: 's', label: 'Dung lượng', children: fmtBytes(data.size) },
            { key: 'e', label: 'Đóng gói lúc', children: fmtTime(data.exported_at) },
            { key: 'n', label: 'Số mô hình', children: `${data.runs.length} (${data.runs.filter((r) => r.primary).length} chính, ${data.runs.filter((r) => r.member).length} thành viên ensemble)` },
            { key: 'sig', label: 'Chữ ký', children: <Tag color="green">hợp lệ (MODEL_SIGNING_KEY của máy này)</Tag> },
            { key: 'v', label: 'Thư viện máy đóng gói', span: 2, children: Object.entries(data.versions ?? {}).map(([k, v]) => `${k} ${v}`).join(' · ') || '—' },
          ]} />
          <DataTable<ExportRunInfo> bordered={false} size="small" rowKey="run_code" dataSource={data.runs} unit="mô hình"
            description="Mô hình chính được chọn dùng khi nhập có tích &quot;Dùng luôn&quot;; thành viên ensemble được nhập kèm nhưng không được chọn."
            filters={[
              { key: 'q', type: 'search', placeholder: 'Tìm mã / tên mô hình', width: 220 },
              { key: 'task', type: 'select', placeholder: 'Bài toán', options: Object.entries(TASK_LABEL).map(([value, label]) => ({ value, label })) },
            ]}
            match={(r, f) => textMatch(f.q, r.run_code, r.model_name) && (!f.task || r.task === f.task)}
            columns={[
              { title: 'Mô hình', dataIndex: 'model_name', render: (v: string, r) => <Space direction="vertical" size={0}>
                <Space size={4} wrap>{v}{r.primary ? <Tag color="geekblue">chính</Tag> : null}{r.member ? <Tag>thành viên ensemble</Tag> : null}</Space>
                <Text type="secondary" style={{ fontSize: 12 }}>{r.run_code}</Text></Space> },
              { title: 'Bài toán', dataIndex: 'task', render: (v: string) => TASK_LABEL[v] ?? v },
              { title: 'Phiên bản', dataIndex: 'version', align: 'center', render: (v: number | null) => (v == null ? '—' : <Tag>v{v}</Tag>) },
              { title: 'Dữ liệu', dataIndex: 'dataset', render: (v: string) => (v?.includes('+social') ? 'UIT + MXH' : 'UIT') },
              { title: 'F1 test UIT', dataIndex: 'f1_macro', align: 'right', render: (v: number) => (v == null ? '—' : pct(v)) },
              { title: 'F1 MXH', dataIndex: 'f1_social', align: 'right', render: (v: number | null) => (v == null ? '—' : pct(v)) },
              { title: 'Dung lượng', dataIndex: 'size', align: 'right', render: (v: number, r) => <span title={`${r.files} file`}>{fmtBytes(v)}</span> },
              { title: 'Huấn luyện lúc', dataIndex: 'created_at', render: fmtTime },
              { title: 'Trên máy này', dataIndex: 'here', render: (v: ExportRunInfo['here']) => <Tag color={HERE[v].color} title={HERE[v].tip}>{HERE[v].label}</Tag> },
            ]} />
        </Space>
      )}
    </Modal>
  )
}
