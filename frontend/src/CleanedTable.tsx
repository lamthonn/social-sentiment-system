import { useEffect, useState } from 'react'
import { Select, Space, Table, Tag, Typography, message } from 'antd'
import { api, type CleanPost, type Dataset } from './api'
import { fmtTime } from './ui'

const { Text } = Typography

const FLAGS = [
  { value: 'usable', label: 'Dùng được (tiếng Việt, không spam, không trùng)' },
  { value: 'spam', label: 'Spam' },
  { value: 'duplicate', label: 'Trùng lặp' },
  { value: 'other_lang', label: 'Không phải tiếng Việt' },
]

/** Bài đã làm sạch của một bộ dữ liệu (chỉ clean_text đã che thông tin cá nhân). `reloadKey` đổi thì tải lại. */
export default function CleanedTable({ dataset, reloadKey = 0 }: { dataset: Dataset; reloadKey?: number }) {
  const [data, setData] = useState<CleanPost[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [flag, setFlag] = useState<string | undefined>(undefined)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    setLoading(true)
    api.cleanPosts({ page, pageSize, dataset, flag })
      .then((r) => { setData(r.items); setTotal(r.total) })
      .catch(() => message.error('Không tải được dữ liệu đã làm sạch'))
      .finally(() => setLoading(false))
  }, [page, pageSize, dataset, flag, reloadKey])

  return (
    <div>
      <Space style={{ marginBottom: 12 }}>
        <Text>Lọc:</Text>
        <Select allowClear style={{ width: 320 }} placeholder="Tất cả bài đã làm sạch" value={flag} options={FLAGS}
          onChange={(v) => { setPage(1); setFlag(v) }} />
      </Space>
      <Table<CleanPost> rowKey="id" dataSource={data} loading={loading} scroll={{ x: true }}
        pagination={{ current: page, pageSize, total, showSizeChanger: true, showTotal: (t) => `${t} bài`,
          onChange: (p, ps) => { setPage(p); setPageSize(ps) } }}
        columns={[
          { title: 'Nền tảng', dataIndex: 'platform', width: 100, render: (v: string) => <Tag color={v === 'youtube' ? 'red' : 'geekblue'}>{v}</Tag> },
          { title: 'Chủ đề', dataIndex: 'category', width: 140, render: (v: string | null) => (v ? <Tag>{v}</Tag> : <Text type="secondary">—</Text>) },
          { title: 'Nội dung đã làm sạch', dataIndex: 'clean_text', render: (v: string) => (v.length > 200 ? `${v.slice(0, 200)}…` : v) },
          { title: 'Đánh dấu', width: 200, render: (_, r) => (
            <Space size={4} wrap>
              <Tag color={r.lang === 'vi' ? 'green' : 'default'}>{r.lang}</Tag>
              {r.is_spam && <Tag color="orange">spam</Tag>}
              {r.is_duplicate && <Tag color="purple">trùng</Tag>}
            </Space>
          ) },
          { title: 'Làm sạch lúc', dataIndex: 'processed_at', width: 170, render: fmtTime },
        ]} />
    </div>
  )
}
