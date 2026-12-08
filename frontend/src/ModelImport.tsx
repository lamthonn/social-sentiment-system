// (Nam, T-56) Đẩy mô hình đã huấn luyện ở máy khác (máy có GPU) lên server: tải gói .sssmodel đã ký.
// Server kiểm chữ ký HMAC (MODEL_SIGNING_KEY) trước khi giải nén, nhập nền, chạy cổng kiểm định rồi mới cho chọn.
import { useEffect, useRef, useState } from 'react'
import { Alert, Button, Card, Checkbox, Progress, Space, Tag, Typography, message } from 'antd'
import { modelImportApi, type PipelineRunInfo } from './api'
import { fmtTime } from './ui'

const { Text, Paragraph } = Typography

type ImportInfo = {
  file?: string; imported?: string[]; skipped?: string[]; error?: string
  results?: Record<string, { passed: boolean; f1_social: number | null; f1_social_source: number | null; f1_social_scored_here: boolean }>
}

export default function ModelImport({ onDone }: { onDone: () => void }) {
  const [file, setFile] = useState<File | null>(null)
  const [selectAfter, setSelectAfter] = useState(false)
  const [progress, setProgress] = useState<number | null>(null)
  const [last, setLast] = useState<PipelineRunInfo | null>(null)
  const [waiting, setWaiting] = useState(false)
  const input = useRef<HTMLInputElement>(null)
  const ctrl = useRef<AbortController | null>(null)

  const refresh = () => modelImportApi.lastRun().then((r) => {
    const run = r.items[0] ?? null
    setLast(run)
    return run
  }).catch(() => null)

  useEffect(() => { refresh() }, [])
  // đang nhập nền: hỏi lại mỗi 3 giây tới khi lượt nhập kết thúc
  useEffect(() => {
    if (!waiting) return
    const t = setInterval(async () => {
      const run = await refresh()
      if (run && run.status !== 'running') {
        setWaiting(false)
        if (run.status === 'success') { message.success('Đã nhập mô hình'); onDone() } else message.error('Nhập mô hình thất bại - xem chi tiết bên dưới')
      }
    }, 3000)
    return () => clearInterval(t)
  }, [waiting])

  const upload = async () => {
    if (!file) return
    setProgress(0)
    ctrl.current = new AbortController()
    try {
      const r = await modelImportApi.upload(file, selectAfter, setProgress, ctrl.current.signal)
      message.info(`Chữ ký hợp lệ. Đang nhập ${r.runs.join(', ')} (kiểm định + nạp thử có thể mất vài phút)`, 6)
      setFile(null)
      if (input.current) input.current.value = ''
      setWaiting(true)
      setTimeout(refresh, 1000)
    } catch (e) {
      message.error((e as Error).message, 8)
    } finally {
      setProgress(null)
      ctrl.current = null
    }
  }

  const info = (last?.info && typeof last.info === 'object' ? last.info : {}) as ImportInfo
  return (
    <Card size="small" title="Đẩy mô hình từ máy khác lên (gói .sssmodel)">
      <Space direction="vertical" style={{ width: '100%' }}>
        <Paragraph type="secondary" style={{ margin: 0 }}>
          Trên máy đã huấn luyện, gộp mọi mô hình đang dùng vào 1 file: <Text code>python -m models.sentiment.bundle export --selected</Text> (hoặc <Text code>--run-code &lt;mã&gt;</Text> cho từng mô hình), rồi chọn file đó ở đây.
          Gói được ký bằng <Text code>MODEL_SIGNING_KEY</Text>, khóa này phải giống nhau trong <Text code>.env</Text> của hai máy.
          Server kiểm chữ ký trước khi giải nén, rồi chạy cổng kiểm định và nạp thử. Sau đó mô hình hiện trong bảng bên dưới và chọn được như mô hình huấn luyện tại chỗ.
          Gói được gửi thành từng phần nhỏ, 4 phần song song, lỗi mạng tự thử lại. Nếu dừng giữa chừng, chọn lại đúng file đó để tải tiếp từ chỗ dừng.
          Từ dòng lệnh: <Text code>python -m models.sentiment.bundle push &lt;gói&gt; --url &lt;địa chỉ webapp&gt; --user &lt;admin&gt;</Text>.
        </Paragraph>
        <Space wrap>
          <input ref={input} type="file" accept=".sssmodel,.zip" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          <Checkbox checked={selectAfter} onChange={(e) => setSelectAfter(e.target.checked)}>Dùng luôn sau khi nhập (phải qua kiểm định)</Checkbox>
          <Button type="primary" disabled={!file || progress !== null || waiting} loading={progress !== null || waiting} onClick={upload}>
            Tải lên và nhập
          </Button>
          {progress !== null && <Button danger onClick={() => ctrl.current?.abort()}>Tạm dừng</Button>}
          {file && <Text type="secondary">{(file.size / 1024 ** 2).toFixed(1)} MB</Text>}
        </Space>
        {progress !== null && <Progress percent={progress} size="small" />}
        {last && (
          <Alert
            type={last.status === 'success' ? 'success' : last.status === 'running' ? 'info' : 'error'} showIcon
            message={<Space wrap>
              <Text>Lượt nhập gần nhất ({fmtTime(last.started_at)}, bởi {last.triggered_by}):</Text>
              <Tag color={last.status === 'success' ? 'green' : last.status === 'running' ? 'blue' : 'red'}>{last.status}</Tag>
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
        )}
      </Space>
    </Card>
  )
}
