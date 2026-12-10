import { useEffect, useState } from 'react'
import { Tag, Typography, message } from 'antd'
import { api, type Dataset, type RawPost } from './api'
import CleanDataButton from './CleanDataButton'
import DataTable from './DataTable'  // (Nam, T-58) bảng dùng chung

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

  return (
    <DataTable<RawPost>
      bordered={false}
      rowKey="id"
      columns={columns}
      dataSource={data}
      loading={loading}
      unit="bài"
      description="Chỉ hiện bài chưa làm sạch. Sau khi làm sạch, bài chuyển sang mục Làm sạch của cùng menu."
      server={{ total, page, pageSize, onChange: (newPage, newPageSize) => { setPage(newPage); setPageSize(newPageSize) } }}
      filterValues={{ platform, category }}
      onFiltersChange={(f) => {
        setPage(1)
        setPlatform(f.platform as string | undefined)
        setCategory(f.category as string | undefined)
      }}
      filters={[
        { key: 'platform', type: 'select', placeholder: 'Nền tảng: tất cả', width: 170, options: [{ value: 'youtube', label: 'YouTube' }, { value: 'tiktok', label: 'TikTok' }] },
        { key: 'category', type: 'select', placeholder: 'Chủ đề: tất cả', width: 200, options: categoryOptions.map((c) => ({ value: c, label: c })) },
      ]}
      toolbar={<CleanDataButton dataset={dataset} pending={total} onDone={() => { setPage(1); setReloadKey((k) => k + 1) }} />}
    />
  )
}
