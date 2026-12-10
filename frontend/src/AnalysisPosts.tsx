import { useEffect, useState } from 'react'
import { Descriptions, Modal, Space, Tag, Typography, message } from 'antd'
import { api, type AnalysisPost, type AnalysisQuery, type ModelChoice } from './api'
import DataTable, { viewColumn, type FilterValues } from './DataTable'
import { EMOTION_COLOR, EMOTION_ORDER, LabelTag, SENTIMENT_COLOR, SENTIMENT_ORDER, fmtTime } from './ui'

const { Text, Paragraph } = Typography
const NO_CHOICE: ModelChoice = {}  // hằng số: tránh tạo object mới mỗi lần render (vòng lặp useEffect)

export default function AnalysisPosts({ isAdmin, choice = NO_CHOICE }: { isAdmin: boolean; choice?: ModelChoice }) {
  const [paging, setPaging] = useState({ page: 1, page_size: 20 })
  const [filters, setFilters] = useState<FilterValues>({})
  const [data, setData] = useState<{ items: AnalysisPost[]; total: number }>({ items: [], total: 0 })
  const [categories, setCategories] = useState<string[]>([])
  const [loading, setLoading] = useState(false)
  const [view, setView] = useState<AnalysisPost | null>(null)

  useEffect(() => { api.postCategories().then(setCategories).catch(() => {}) }, [])
  useEffect(() => { setPaging((p) => ({ ...p, page: 1 })) }, [choice])
  useEffect(() => {
    const q: AnalysisQuery = {
      ...paging, ...choice,
      q: filters.q as string | undefined, category: filters.category as string | undefined, platform: filters.platform as string | undefined,
      sentiment: filters.sentiment as string | undefined, emotion: filters.emotion as string | undefined, include_spam: filters.include_spam ? true : undefined,
    }
    setLoading(true)
    api.analysisPosts(q).then(setData).catch((e) => message.error(e.message)).finally(() => setLoading(false))
  }, [paging, filters, choice])

  return (
    <>
      <DataTable<AnalysisPost>
        title="Bài đã phân tích" rowKey="id" loading={loading} dataSource={data.items} unit="bài"
        description={<>Văn bản hiển thị là bản đã làm sạch: số điện thoại, email, @tên đã được che.{isAdmin ? ' Quản trị bấm icon mắt để xem nội dung gốc.' : ''}</>}
        server={{ total: data.total, page: paging.page, pageSize: paging.page_size, onChange: (page, page_size) => setPaging({ page, page_size }) }}
        filterValues={filters} onFiltersChange={(f) => { setFilters(f); setPaging((p) => ({ ...p, page: 1 })) }}
        filters={[
          { key: 'q', type: 'search', placeholder: 'Tìm trong nội dung…', width: 240 },
          { key: 'category', type: 'select', placeholder: 'Chủ đề thu thập', options: categories.map((c) => ({ value: c, label: c })) },
          { key: 'sentiment', type: 'select', placeholder: 'Quan điểm', options: SENTIMENT_ORDER.map((l) => ({ value: l, label: <Tag color={SENTIMENT_COLOR[l]}>{l}</Tag> })), width: 150 },
          { key: 'emotion', type: 'select', placeholder: 'Cảm xúc', options: EMOTION_ORDER.map((l) => ({ value: l, label: <Tag color={EMOTION_COLOR[l]}>{l}</Tag> })), width: 150 },
          { key: 'platform', type: 'select', placeholder: 'Nền tảng', options: [{ value: 'youtube', label: 'YouTube' }, { value: 'tiktok', label: 'TikTok' }], width: 130 },
          { key: 'include_spam', type: 'checkbox', label: 'Hiện cả spam/trùng lặp' },
        ]}
        columns={[
          { title: 'Thời gian', dataIndex: 'posted_at', width: 160, render: (v, r) => fmtTime(v ?? r.collected_at) },
          { title: 'Chủ đề', dataIndex: 'category', width: 140, render: (v) => (v ? <Tag>{v}</Tag> : '—') },
          { title: 'Nội dung (đã làm sạch)', dataIndex: 'text', render: (v: string | null, r) => (
            <span>{v ? (v.length > 220 ? `${v.slice(0, 220)}…` : v) : <Text type="secondary">chưa làm sạch</Text>}
              {r.is_spam ? <Tag color="orange" style={{ marginLeft: 6 }}>spam</Tag> : null}
              {r.lang && r.lang !== 'vi' ? <Tag style={{ marginLeft: 6 }}>{r.lang}</Tag> : null}</span>
          ) },
          { title: 'Quan điểm', dataIndex: 'sentiment', width: 130, render: (v, r) => <LabelTag label={v} score={r.sentiment_score} palette={SENTIMENT_COLOR} /> },
          { title: 'Cảm xúc', dataIndex: 'emotion', width: 140, render: (v, r) => <LabelTag label={v} score={r.emotion_score} palette={EMOTION_COLOR} /> },
          { title: 'Tác giả (băm)', dataIndex: 'author_hash', width: 130, render: (v) => <Text code>{v}</Text> },
          viewColumn<AnalysisPost>(setView, { tip: 'Xem bài' }),
        ]}
      />
      <Modal open={!!view} onCancel={() => setView(null)} footer={null} width={760} title="Chi tiết bài đã phân tích" destroyOnHidden>
        {view && (
          <Space direction="vertical" size={12} style={{ width: '100%' }}>
            <Descriptions size="small" bordered column={1} styles={{ label: { width: 170 } }} items={[
              { key: 'clean', label: 'Nội dung đã làm sạch', children: view.text ?? <Text type="secondary">chưa làm sạch</Text> },
              ...(isAdmin ? [{ key: 'raw', label: 'Nội dung gốc', children: view.content ? <Paragraph style={{ margin: 0 }}>{view.content}</Paragraph> : '—' }] : []),
              { key: 's', label: 'Quan điểm', children: <LabelTag label={view.sentiment} score={view.sentiment_score} palette={SENTIMENT_COLOR} /> },
              { key: 'e', label: 'Cảm xúc', children: <LabelTag label={view.emotion} score={view.emotion_score} palette={EMOTION_COLOR} /> },
              { key: 'c', label: 'Chủ đề thu thập', children: view.category ?? '—' },
              { key: 'p', label: 'Nền tảng', children: view.platform },
              { key: 'f', label: 'Đánh dấu', children: <Space size={4}>{view.lang && <Tag color={view.lang === 'vi' ? 'green' : 'default'}>{view.lang}</Tag>}{view.is_spam && <Tag color="orange">spam</Tag>}</Space> },
              { key: 't', label: 'Đăng lúc', children: fmtTime(view.posted_at) },
              { key: 'ct', label: 'Thu thập lúc', children: fmtTime(view.collected_at) },
              { key: 'a', label: 'Tác giả (băm)', children: <Text code>{view.author_hash}</Text> },
            ]} />
            {isAdmin && <Text type="secondary" style={{ fontSize: 12 }}>Xem nội dung gốc được ghi vào nhật ký truy cập.</Text>}
          </Space>
        )}
      </Modal>
    </>
  )
}
