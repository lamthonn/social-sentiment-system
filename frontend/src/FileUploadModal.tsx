// (Nam, T-58) Modal tải file lên dùng chung: chọn file hoặc kéo thả, kiểm tra đuôi / dung lượng trước khi gửi,
// thanh tiến độ, tạm dừng. Việc gửi file do `onSubmit` của bên gọi đảm nhận (VD: tải theo từng phần ở api.ts).
import { useRef, useState, type ReactNode } from 'react'
import { Alert, Button, Modal, Progress, Space, Typography, Upload } from 'antd'
import { FileOutlined, InboxOutlined } from '@ant-design/icons'

const { Text } = Typography

export const fmtBytes = (n: number) => {
  if (n >= 1024 ** 3) return `${(n / 1024 ** 3).toFixed(2)} GB`
  if (n >= 1024 ** 2) return `${(n / 1024 ** 2).toFixed(1)} MB`
  if (n >= 1024) return `${(n / 1024).toFixed(0)} KB`
  return `${n} byte`
}

export interface FileUploadModalProps {
  open: boolean
  title: ReactNode
  /** Đuôi file được nhận, VD ['.sssmodel']. Rỗng = mọi loại file. */
  accept?: string[]
  /** Dung lượng tối đa (byte). */
  maxBytes?: number
  /** Kiểm tra thêm, trả chuỗi lỗi nếu không hợp lệ. */
  validate?: (file: File) => string | null
  /** Hướng dẫn hiển thị trên vùng kéo thả. */
  description?: ReactNode
  /** Tùy chọn thêm (VD checkbox) hiển thị dưới vùng kéo thả. */
  children?: ReactNode
  okText?: string
  /** Gửi file. Ném lỗi = hiện lỗi trong modal và giữ modal mở. `signal` bị hủy khi người dùng bấm Tạm dừng. */
  onSubmit: (file: File, onProgress: (percent: number) => void, signal: AbortSignal) => Promise<void>
  onClose: () => void
}

export default function FileUploadModal({
  open, title, accept = [], maxBytes, validate, description, children, okText = 'Tải lên', onSubmit, onClose,
}: FileUploadModalProps) {
  const [file, setFile] = useState<File | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [progress, setProgress] = useState<number | null>(null)
  const ctrl = useRef<AbortController | null>(null)
  const busy = progress !== null

  const check = (f: File): string | null => {
    const name = f.name.toLowerCase()
    if (accept.length && !accept.some((ext) => name.endsWith(ext.toLowerCase()))) {
      return `Chỉ nhận file ${accept.join(', ')} - "${f.name}" không đúng loại`
    }
    if (f.size === 0) return 'File rỗng'
    if (maxBytes && f.size > maxBytes) return `File ${fmtBytes(f.size)} vượt giới hạn ${fmtBytes(maxBytes)}`
    return validate?.(f) ?? null
  }

  const pick = (f: File) => {
    const err = check(f)
    setError(err)
    setFile(err ? null : f)
    return false  // không để antd tự tải lên
  }

  const reset = () => { setFile(null); setError(null); setProgress(null); ctrl.current = null }

  const submit = async () => {
    if (!file) { setError('Chưa chọn file'); return }
    const err = check(file)
    if (err) { setError(err); return }
    setError(null)
    setProgress(0)
    ctrl.current = new AbortController()
    try {
      await onSubmit(file, setProgress, ctrl.current.signal)
      reset()
      onClose()
    } catch (e) {
      setError((e as Error).message)
      setProgress(null)
    }
  }

  const close = () => {
    if (busy) {
      Modal.confirm({
        title: 'Đang tải lên - dừng lại?', content: 'Phần đã gửi được giữ lại; chọn lại đúng file này để tải tiếp.',
        okText: 'Dừng và đóng', cancelText: 'Tiếp tục tải', okButtonProps: { danger: true },
        onOk: () => { ctrl.current?.abort(); reset(); onClose() },
      })
      return
    }
    reset()
    onClose()
  }

  return (
    <Modal open={open} title={title} onCancel={close} maskClosable={!busy} destroyOnHidden width={620}
      footer={[
        busy
          ? <Button key="pause" danger onClick={() => ctrl.current?.abort()}>Tạm dừng</Button>
          : <Button key="cancel" onClick={close}>Hủy</Button>,
        <Button key="ok" type="primary" disabled={!file} loading={busy} onClick={submit}>{okText}</Button>,
      ]}>
      <Space direction="vertical" size={12} style={{ width: '100%' }}>
        <Upload.Dragger multiple={false} showUploadList={false} disabled={busy} accept={accept.join(',') || undefined} beforeUpload={pick}>
          <p className="ant-upload-drag-icon"><InboxOutlined /></p>
          <p className="ant-upload-text">Bấm để chọn file hoặc kéo thả file vào đây</p>
          <p className="ant-upload-hint">
            {accept.length ? `Nhận: ${accept.join(', ')}` : 'Mọi loại file'}{maxBytes ? ` · tối đa ${fmtBytes(maxBytes)}` : ''}
          </p>
        </Upload.Dragger>
        {description && <Text type="secondary">{description}</Text>}
        {file && (
          <Space>
            <FileOutlined /><Text strong>{file.name}</Text><Text type="secondary">{fmtBytes(file.size)}</Text>
            {!busy && <Button size="small" type="link" onClick={() => setFile(null)}>Bỏ chọn</Button>}
          </Space>
        )}
        {children}
        {busy && <Progress percent={progress ?? 0} status="active" />}
        {error && <Alert type="error" showIcon message={error} />}
      </Space>
    </Modal>
  )
}
