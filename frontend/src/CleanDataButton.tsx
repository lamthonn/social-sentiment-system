import { useEffect, useRef, useState } from 'react'
import { Alert, Button, Modal, Space, Steps, Tag, Typography, message } from 'antd'
import { api, modelApi, type Dataset } from './api'

const { Text, Paragraph } = Typography

// Các bước của preprocessing/text.py:clean_text (đúng thứ tự thực hiện) và các cờ đánh dấu của step_clean
const TRANSFORMS = [
  { title: 'Chuẩn hóa Unicode (NFC)', desc: 'Đưa chữ có dấu về một dạng mã thống nhất.' },
  { title: 'Che thông tin cá nhân', desc: 'Số điện thoại, email, @tên người dùng được thay bằng xxsđt, xxemail, xxngườidùng.' },
  { title: 'Bỏ đường dẫn (URL)', desc: 'Xóa liên kết http(s):// và www.' },
  { title: 'Đổi chữ thường, bỏ dấu #', desc: 'Hashtag được trích riêng trước bước này.' },
  { title: 'Chuẩn vị trí dấu thanh', desc: 'hoà → hòa, thuý → thúy (không đụng các từ đúng như cứu, rượu).' },
  { title: 'Gộp ký tự và emoji kéo dài', desc: 'đẹppppp → đẹp, quáaaa → quá, 😍😍😍 → 😍. Chữ số và dấu câu giữ nguyên.' },
  { title: 'Chuẩn hóa teencode', desc: 'ko → không, đc → được, mn → mọi người…' },
  { title: 'Chuẩn khoảng trắng', desc: 'Gộp khoảng trắng thừa, bỏ khoảng trắng đầu và cuối.' },
]
const FLAGS = [
  { tag: 'Ngôn ngữ', color: 'blue', desc: 'vi (tiếng Việt), other (ngôn ngữ khác), unk (quá ngắn, chưa rõ).' },
  { tag: 'Spam', color: 'orange', desc: 'Quảng cáo kèm link hoặc số điện thoại, có từ 2 đường dẫn trở lên, hoặc gần như không có chữ.' },
  { tag: 'Trùng lặp', color: 'purple', desc: 'Cùng một tác giả đăng cùng nội dung (sau khi làm sạch).' },
]

/** Nút "Làm sạch dữ liệu": hiện các bước làm sạch và cho chạy bước `clean`; chạy xong gọi `onDone`. */
export default function CleanDataButton({ dataset = 'train', pending, onDone }: { dataset?: Dataset; pending?: number; onDone: () => void }) {
  const [open, setOpen] = useState(false)
  const [running, setRunning] = useState(false)
  const timer = useRef<ReturnType<typeof setInterval>>(undefined)

  useEffect(() => () => clearInterval(timer.current), [])

  const waitUntilDone = () => {
    timer.current = setInterval(async () => {
      try {
        const r = await api.pipelineRuns(1, 'clean', dataset)
        if (r.running.includes(`clean:${dataset}`)) return
        clearInterval(timer.current)
        setRunning(false)
        const last = r.items.find((x) => x.step === 'clean')
        if (last?.status === 'failed') message.error('Làm sạch bị lỗi, xem chi tiết ở Lịch sử chạy')
        else message.success(`Làm sạch xong: ${last?.records_in ?? 0} bài`)
        onDone()
      } catch { /* lỗi mạng thoáng qua: thử lại ở lượt sau */ }
    }, 3000)
  }

  const start = async () => {
    setRunning(true)
    try {
      await modelApi.runStep({ step: 'clean', dataset })
      message.success('Đã bắt đầu làm sạch')
      waitUntilDone()
    } catch (e) {
      setRunning(false)
      message.error((e as Error).message)
    }
  }

  return (
    <>
      <Button type="primary" onClick={() => setOpen(true)} loading={running}>Làm sạch dữ liệu</Button>
      <Modal title="Làm sạch dữ liệu" open={open} onCancel={() => setOpen(false)} width={680}
        footer={[
          <Button key="close" onClick={() => setOpen(false)}>Đóng</Button>,
          <Button key="run" type="primary" loading={running} onClick={start}>Chạy làm sạch</Button>,
        ]}>
        <Alert type="info" showIcon style={{ marginBottom: 16 }}
          message={pending === undefined ? 'Làm sạch các bài mới thu (chưa có bản làm sạch).' : <>Đang có <b>{pending}</b> bài chưa làm sạch (theo bộ lọc hiện tại).</>}
          description="Bài sau khi làm sạch sẽ chuyển sang mục Làm sạch. Nội dung gốc không bị sửa hay xóa." />
        <Paragraph strong style={{ marginBottom: 8 }}>1. Biến đổi văn bản (theo thứ tự)</Paragraph>
        <Steps direction="vertical" size="small" current={-1}
          items={TRANSFORMS.map((t) => ({ title: t.title, description: t.desc }))} />
        <Paragraph strong style={{ margin: '16px 0 8px' }}>2. Đánh dấu bài (không xóa, chỉ loại khỏi dự đoán và xu hướng)</Paragraph>
        <Space direction="vertical" size={6}>
          {FLAGS.map((f) => <Text key={f.tag}><Tag color={f.color}>{f.tag}</Tag>{f.desc}</Text>)}
        </Space>
        <Paragraph type="secondary" style={{ margin: '16px 0 0' }}>
          Các bước trên là cố định, chưa chỉnh được trong giao diện. Khi đổi cách làm sạch (đổi phiên bản), bài đã làm sạch bằng phiên bản cũ sẽ được làm lại ở lần chạy sau.
        </Paragraph>
      </Modal>
    </>
  )
}
