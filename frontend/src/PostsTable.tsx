import { useEffect, useState } from 'react'
import { Select, Space, Table, Tag, Typography, message } from 'antd'
import type { TablePaginationConfig } from 'antd/es/table'
import { api, type Dataset, type RawPost } from './api'
import CleanDataButton from './CleanDataButton'

const { Text } = Typography

function formatDateTime(value: string | null): string {
  if (!value) return '—'
  return new Date(value).toLocaleString('vi-VN')
}

export default function PostsTable({ dataset = 'train' }: { dataset?: Dataset }) {
  const [data, setData] = useState<RawPost[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [platform, setPlatform] = useState<string | undefined>(undefined)
  const [category, setCategory] = useState<string | undefined>(undefined)
  const [categoryOptions, setCategoryOptions] = useState<string[]>([])
  const [loading, setLoading] = useState(false)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    api.postCategories(dataset).then(setCategoryOptions).catch(() => {
      // Không chặn màn hình nếu lỗi - chỉ là dropdown filter, không có cũng không sao.
    })
  }, [dataset])

  useEffect(() => {
    setLoading(true)
    api
      .posts({ page, pageSize, platform, category, dataset })
      .then((res) => {
        setData(res.items)
        setTotal(res.total)
      })
      .catch(() => message.error('Không tải được dữ liệu bài đăng - kiểm tra API/kết nối DB'))
      .finally(() => setLoading(false))
  }, [page, pageSize, platform, category, reloadKey, dataset])

  const columns = [
    {
      title: 'Nền tảng',
      dataIndex: 'platform',
      key: 'platform',
      width: 100,
      render: (value: string) => <Tag color={value === 'youtube' ? 'red' : 'geekblue'}>{value}</Tag>,
    },
    {
      title: 'Chủ đề',
      dataIndex: 'category',
      key: 'category',
      width: 130,
      render: (value: string | null) => (value ? <Tag>{value}</Tag> : <Text type="secondary">—</Text>),
    },
    {
      title: 'Nội dung',
      dataIndex: 'content',
      key: 'content',
      render: (value: string) => <Text>{value.length > 160 ? `${value.slice(0, 160)}…` : value}</Text>,
    },
    {
      title: 'Tác giả (hash)',
      dataIndex: 'author_hash',
      key: 'author_hash',
      width: 130,
      render: (value: string) => <Text code>{value.slice(0, 10)}…</Text>,
    },
    {
      title: 'Đăng lúc',
      dataIndex: 'posted_at',
      key: 'posted_at',
      width: 170,
      render: formatDateTime,
    },
    {
      title: 'Thu thập lúc',
      dataIndex: 'collected_at',
      key: 'collected_at',
      width: 170,
      render: formatDateTime,
    },
  ]

  const pagination: TablePaginationConfig = {
    current: page,
    pageSize,
    total,
    showSizeChanger: true,
    showTotal: (t) => `${t} bài`,
    onChange: (newPage, newPageSize) => {
      setPage(newPage)
      setPageSize(newPageSize)
    },
  }

  return (
    <div>
      <Text type="secondary" style={{ display: 'block', marginBottom: 12 }}>
        Chỉ hiện bài chưa làm sạch. Sau khi làm sạch, bài chuyển sang mục Làm sạch của cùng menu.
      </Text>
      <Space style={{ marginBottom: 16 }}>
        <Text>Lọc nền tảng:</Text>
        <Select
          allowClear
          style={{ width: 160 }}
          placeholder="Tất cả"
          value={platform}
          onChange={(value) => {
            setPage(1)
            setPlatform(value)
          }}
          options={[
            { value: 'youtube', label: 'YouTube' },
            { value: 'tiktok', label: 'TikTok' },
          ]}
        />
        <Text>Lọc chủ đề:</Text>
        <Select
          allowClear
          style={{ width: 200 }}
          placeholder="Tất cả"
          value={category}
          onChange={(value) => {
            setPage(1)
            setCategory(value)
          }}
          options={categoryOptions.map((c) => ({ value: c, label: c }))}
        />
        <CleanDataButton dataset={dataset} pending={total} onDone={() => { setPage(1); setReloadKey((k) => k + 1) }} />
      </Space>
      <Table
        rowKey="id"
        columns={columns}
        dataSource={data}
        loading={loading}
        pagination={pagination}
        scroll={{ x: true }}
      />
    </div>
  )
}
