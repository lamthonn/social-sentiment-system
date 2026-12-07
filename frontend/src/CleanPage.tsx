import { useState } from 'react'
import { Card, Space, Typography } from 'antd'
import type { Dataset } from './api'
import CleanDataButton from './CleanDataButton'
import CleanedTable from './CleanedTable'
import CleanResultCard from './CleanResultCard'

const { Text } = Typography

/** Mục "Làm sạch" của một menu: chạy làm sạch, xem kết quả lượt gần nhất và danh sách bài đã làm sạch. */
export default function CleanPage({ dataset }: { dataset: Dataset }) {
  const [reloadKey, setReloadKey] = useState(0)
  return (
    <Space direction="vertical" size={16} style={{ width: '100%' }}>
      <Card size="small" title="Làm sạch dữ liệu"
        extra={<CleanDataButton dataset={dataset} onDone={() => setReloadKey((k) => k + 1)} />}>
        <Text type="secondary">
          {dataset === 'train'
            ? 'Làm sạch các bình luận đã thu cho việc huấn luyện: che thông tin cá nhân, chuẩn hóa chữ, đánh dấu spam, trùng và ngôn ngữ.'
            : 'Làm sạch các bình luận đã thu để dự đoán, bằng đúng quy trình như khi làm dữ liệu huấn luyện.'}
          {' '}Bấm “Làm sạch dữ liệu” để xem các bước và chạy. Bài chưa làm sạch xem ở mục Thu thập › Dữ liệu thô (chỉ quản trị).
        </Text>
      </Card>
      <CleanResultCard runId={reloadKey} dataset={dataset} />
      <Card size="small" title="Bài đã làm sạch"><CleanedTable dataset={dataset} reloadKey={reloadKey} /></Card>
    </Space>
  )
}
