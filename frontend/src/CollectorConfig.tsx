import { useEffect, useState } from 'react'
import {
  Button,
  Card,
  Form,
  Input,
  InputNumber,
  Modal,
  Popconfirm,
  Progress,
  Select,
  Space,
  Switch,
  Tag,
  Typography,
  message,
} from 'antd'
import { PlusOutlined } from '@ant-design/icons'
import DataTable, { textMatch } from './DataTable'  // (Nam, T-58) bảng dùng chung
import {
  api,
  modelApi,
  type Dataset,
  type SchedulerStatus,
  type SearchQuery,
  type SearchQueryInput,
  type TrackedChannel,
  type TrackedChannelInput,
  type TrackedVideo,
  type TrackedVideoInput,
} from './api'

const { Title, Text } = Typography

function errorMessage(err: unknown, fallback: string): string {
  return err instanceof Error ? err.message : fallback
}

function SchedulerPanel({ dataset }: { dataset: Dataset }) {
  const [status, setStatus] = useState<SchedulerStatus | null>(null)
  const [toggling, setToggling] = useState(false)
  const [target, setTarget] = useState<number | null>(null)
  const [running, setRunning] = useState(false)
  const isTrain = dataset === 'train'

  const load = () => {
    api.scheduler
      .status(dataset)
      .then((s) => { setStatus(s); setTarget((t) => t ?? s.target_posts ?? null) })
      .catch(() => message.error('Không tải được trạng thái thu thập tự động'))
  }

  useEffect(() => {
    load()
    const timer = setInterval(load, 15_000)
    return () => clearInterval(timer)
  }, [dataset])

  const handleToggle = async (enabled: boolean) => {
    setToggling(true)
    try {
      setStatus(await api.scheduler.toggle(enabled, dataset, isTrain && enabled && target ? target : undefined))
      message.success(enabled ? 'Đã bật job thu thập' : 'Đã tắt job thu thập')
    } catch (err) {
      message.error(errorMessage(err, 'Cập nhật thất bại'))
    } finally {
      setToggling(false)
    }
  }

  const collectNow = async () => {
    setRunning(true)
    try {
      await modelApi.runStep({ step: 'collect', dataset })
      message.success('Đã bắt đầu thu thập, theo dõi ở Lịch sử chạy')
      setTimeout(load, 5000)
    } catch (err) {
      message.error(errorMessage(err, 'Không chạy được'))
    } finally {
      setRunning(false)
    }
  }

  const total = status?.total_posts ?? 0
  const goal = status?.target_posts ?? null
  return (
    <Card style={{ marginBottom: 32 }}>
      <Space direction="vertical" size={14} style={{ width: '100%' }}>
        <Space align="start" size="middle" wrap>
          <Switch checked={status?.enabled ?? false} loading={toggling || !status} onChange={handleToggle} />
          <div>
            <Space>
              <Text strong>{isTrain ? 'Job thu thập dữ liệu train' : 'Thu thập liên tục để dự đoán'}</Text>
              <Tag color={status?.enabled ? 'success' : 'default'}>{status?.enabled ? 'Đang chạy' : 'Đang tắt'}</Tag>
            </Space>
            {status && (
              <div>
                <Text type="secondary">
                  Chu kỳ mỗi {status.poll_interval_minutes} phút
                  {status.enabled && status.next_run_at &&
                    ` — lượt kế tiếp lúc ${new Date(status.next_run_at).toLocaleString('vi-VN')}`}
                </Text>
              </div>
            )}
          </div>
          <Button onClick={collectNow} loading={running}>Thu thập ngay</Button>
        </Space>
        {isTrain && (
          <div>
            <Space wrap>
              <Text>Số bình luận mục tiêu:</Text>
              <InputNumber min={1} step={500} value={target} placeholder="Không giới hạn" onChange={setTarget} style={{ width: 160 }} />
              <Text type="secondary">Job tự tắt khi bộ dữ liệu train đạt mức này (áp dụng khi bật job). Bấm “Thu thập ngay” thì không bị giới hạn.</Text>
            </Space>
            <Progress percent={goal ? Math.min(100, Math.round((total / goal) * 100)) : 0} showInfo={!!goal}
              format={() => `${total.toLocaleString('vi-VN')} / ${goal?.toLocaleString('vi-VN')}`} style={{ marginTop: 8 }} />
            {!goal && <Text type="secondary">Đã có {total.toLocaleString('vi-VN')} bình luận. Chưa đặt mục tiêu nên job chạy tới khi bạn tắt.</Text>}
          </div>
        )}
        {!isTrain && <Text type="secondary">Đã có {total.toLocaleString('vi-VN')} bình luận trong bộ dữ liệu dự đoán.</Text>}
      </Space>
    </Card>
  )
}

function SearchQueriesPanel({ dataset }: { dataset: Dataset }) {
  const [data, setData] = useState<SearchQuery[]>([])
  const [loading, setLoading] = useState(false)
  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState<SearchQuery | null>(null)
  const [form] = Form.useForm<SearchQueryInput>()

  const load = () => {
    setLoading(true)
    api.searchQueries
      .list(dataset)
      .then(setData)
      .catch(() => message.error('Không tải được danh sách từ khóa'))
      .finally(() => setLoading(false))
  }

  useEffect(load, [dataset])

  const openCreate = () => {
    setEditing(null)
    form.resetFields()
    setModalOpen(true)
  }

  const openEdit = (row: SearchQuery) => {
    setEditing(row)
    form.setFieldsValue(row)
    setModalOpen(true)
  }

  const handleSubmit = async () => {
    const values = await form.validateFields()
    try {
      if (editing) {
        await api.searchQueries.update(editing.id, { ...values, dataset })
      } else {
        await api.searchQueries.create({ ...values, dataset })
      }
      setModalOpen(false)
      load()
    } catch (err) {
      message.error(errorMessage(err, 'Lưu thất bại'))
    }
  }

  const handleDelete = async (id: number) => {
    try {
      await api.searchQueries.remove(id)
      load()
    } catch {
      message.error('Xóa thất bại')
    }
  }

  const handleToggleEnabled = async (row: SearchQuery, enabled: boolean) => {
    try {
      const { id: _id, created_at: _createdAt, ...rest } = row
      await api.searchQueries.update(row.id, { ...rest, dataset, enabled })
      load()
    } catch {
      message.error('Cập nhật thất bại')
    }
  }

  const columns = [
    { title: 'Từ khóa', dataIndex: 'query', key: 'query' },
    {
      title: 'Nền tảng', dataIndex: 'platform', key: 'platform', width: 100,
      render: (value: string) => <Tag color="red">{value}</Tag>,
    },
    { title: 'Số video tối đa/lượt', dataIndex: 'max_videos', key: 'max_videos', width: 150 },
    { title: 'Trong N ngày gần đây', dataIndex: 'published_within_days', key: 'published_within_days', width: 150 },
    {
      title: 'Bật', dataIndex: 'enabled', key: 'enabled', width: 80,
      render: (value: boolean, row: SearchQuery) => (
        <Switch checked={value} onChange={(checked) => handleToggleEnabled(row, checked)} />
      ),
    },
    {
      title: '', key: 'actions', width: 140,
      render: (_: unknown, row: SearchQuery) => (
        <Space>
          <Button size="small" onClick={() => openEdit(row)}>Sửa</Button>
          <Popconfirm title="Xóa từ khóa này?" onConfirm={() => handleDelete(row.id)}>
            <Button size="small" danger>Xóa</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <DataTable<SearchQuery>
        bordered={false}
        rowKey="id"
        columns={columns}
        dataSource={data}
        loading={loading}
        unit="từ khóa"
        extra={<Button type="primary" icon={<PlusOutlined />} onClick={openCreate}>Thêm từ khóa</Button>}
        filters={[
          { key: 'q', type: 'search', placeholder: 'Tìm từ khóa', width: 240 },
          { key: 'enabled', type: 'select', placeholder: 'Trạng thái', width: 150, options: [{ value: 'on', label: 'Đang bật' }, { value: 'off', label: 'Đang tắt' }] },
        ]}
        match={(r, f) => textMatch(f.q, r.query) && (!f.enabled || (f.enabled === 'on') === r.enabled)}
      />
      <Modal
        title={editing ? 'Sửa từ khóa' : 'Thêm từ khóa'}
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        onOk={handleSubmit}
        destroyOnClose
      >
        <Form
          form={form}
          layout="vertical"
          initialValues={{ platform: 'youtube', max_videos: 10, published_within_days: 7, enabled: true }}
        >
          <Form.Item name="query" label="Từ khóa" rules={[{ required: true, message: 'Nhập từ khóa' }]}>
            <Input placeholder='VD: "giá vàng"' />
          </Form.Item>
          <Form.Item name="platform" label="Nền tảng" rules={[{ required: true }]}>
            <Select disabled options={[{ value: 'youtube', label: 'YouTube (hiện chỉ hỗ trợ tìm theo từ khóa cho YouTube)' }]} />
          </Form.Item>
          <Form.Item name="max_videos" label="Số video tối đa/lượt" rules={[{ required: true }]}>
            <InputNumber min={1} max={50} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item
            name="published_within_days"
            label="Chỉ lấy video đăng trong N ngày gần đây"
            rules={[{ required: true }]}
          >
            <InputNumber min={1} max={90} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="enabled" label="Bật" valuePropName="checked">
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

function TrackedVideosPanel({ dataset }: { dataset: Dataset }) {
  const [data, setData] = useState<TrackedVideo[]>([])
  const [loading, setLoading] = useState(false)
  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState<TrackedVideo | null>(null)
  const [form] = Form.useForm<TrackedVideoInput>()

  const load = () => {
    setLoading(true)
    api.trackedVideos
      .list(dataset)
      .then(setData)
      .catch(() => message.error('Không tải được danh sách video'))
      .finally(() => setLoading(false))
  }

  useEffect(load, [dataset])

  const openCreate = () => {
    setEditing(null)
    form.resetFields()
    setModalOpen(true)
  }

  const openEdit = (row: TrackedVideo) => {
    setEditing(row)
    form.setFieldsValue(row)
    setModalOpen(true)
  }

  const handleSubmit = async () => {
    const values = await form.validateFields()
    try {
      if (editing) {
        await api.trackedVideos.update(editing.id, { ...values, dataset })
      } else {
        await api.trackedVideos.create({ ...values, dataset })
      }
      setModalOpen(false)
      load()
    } catch (err) {
      message.error(errorMessage(err, 'Lưu thất bại'))
    }
  }

  const handleDelete = async (id: number) => {
    try {
      await api.trackedVideos.remove(id)
      load()
    } catch {
      message.error('Xóa thất bại')
    }
  }

  const handleToggleEnabled = async (row: TrackedVideo, enabled: boolean) => {
    try {
      await api.trackedVideos.update(row.id, {
        dataset,
        platform: row.platform,
        video_id: row.video_id,
        label: row.label,
        enabled,
      })
      load()
    } catch {
      message.error('Cập nhật thất bại')
    }
  }

  const columns = [
    {
      title: 'Nền tảng', dataIndex: 'platform', key: 'platform', width: 100,
      render: (value: string) => <Tag color={value === 'youtube' ? 'red' : 'geekblue'}>{value}</Tag>,
    },
    { title: 'Video ID', dataIndex: 'video_id', key: 'video_id' },
    {
      title: 'Ghi chú', dataIndex: 'label', key: 'label',
      render: (value: string | null) => value || <Text type="secondary">—</Text>,
    },
    {
      title: 'Bật', dataIndex: 'enabled', key: 'enabled', width: 80,
      render: (value: boolean, row: TrackedVideo) => (
        <Switch checked={value} onChange={(checked) => handleToggleEnabled(row, checked)} />
      ),
    },
    {
      title: '', key: 'actions', width: 140,
      render: (_: unknown, row: TrackedVideo) => (
        <Space>
          <Button size="small" onClick={() => openEdit(row)}>Sửa</Button>
          <Popconfirm title="Xóa video này?" onConfirm={() => handleDelete(row.id)}>
            <Button size="small" danger>Xóa</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <DataTable<TrackedVideo>
        bordered={false}
        rowKey="id"
        columns={columns}
        dataSource={data}
        loading={loading}
        unit="video"
        extra={<Button type="primary" icon={<PlusOutlined />} onClick={openCreate}>Thêm video</Button>}
        filters={[
          { key: 'q', type: 'search', placeholder: 'Tìm mã video / ghi chú', width: 240 },
          { key: 'enabled', type: 'select', placeholder: 'Trạng thái', width: 150, options: [{ value: 'on', label: 'Đang bật' }, { value: 'off', label: 'Đang tắt' }] },
        ]}
        match={(r, f) => textMatch(f.q, r.video_id, r.label) && (!f.enabled || (f.enabled === 'on') === r.enabled)}
      />
      <Modal
        title={editing ? 'Sửa video theo dõi' : 'Thêm video theo dõi'}
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        onOk={handleSubmit}
        destroyOnClose
      >
        <Form form={form} layout="vertical" initialValues={{ platform: 'youtube', enabled: true }}>
          <Form.Item name="platform" label="Nền tảng" rules={[{ required: true }]}>
            <Select
              options={[
                { value: 'youtube', label: 'YouTube' },
                { value: 'tiktok', label: 'TikTok' },
              ]}
            />
          </Form.Item>
          <Form.Item
            name="video_id"
            label="Video ID hoặc URL"
            rules={[{ required: true, message: 'Nhập video ID hoặc dán URL' }]}
          >
            <Input placeholder="Dán URL đầy đủ hoặc chỉ ID cũng được" />
          </Form.Item>
          <Form.Item name="label" label="Ghi chú (tùy chọn)">
            <Input placeholder="VD: Video phát biểu ngày 1/1" />
          </Form.Item>
          <Form.Item name="enabled" label="Bật" valuePropName="checked">
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

function TrackedChannelsPanel({ dataset }: { dataset: Dataset }) {
  const [data, setData] = useState<TrackedChannel[]>([])
  const [loading, setLoading] = useState(false)
  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState<TrackedChannel | null>(null)
  const [form] = Form.useForm<TrackedChannelInput>()

  const load = () => {
    setLoading(true)
    api.trackedChannels
      .list(dataset)
      .then(setData)
      .catch(() => message.error('Không tải được danh sách kênh'))
      .finally(() => setLoading(false))
  }

  useEffect(load, [dataset])

  const openCreate = () => {
    setEditing(null)
    form.resetFields()
    setModalOpen(true)
  }

  const openEdit = (row: TrackedChannel) => {
    setEditing(row)
    form.setFieldsValue(row)
    setModalOpen(true)
  }

  const handleSubmit = async () => {
    const values = await form.validateFields()
    try {
      if (editing) {
        await api.trackedChannels.update(editing.id, { ...values, dataset })
      } else {
        await api.trackedChannels.create({ ...values, dataset })
      }
      setModalOpen(false)
      load()
    } catch (err) {
      message.error(errorMessage(err, 'Lưu thất bại'))
    }
  }

  const handleDelete = async (id: number) => {
    try {
      await api.trackedChannels.remove(id)
      load()
    } catch {
      message.error('Xóa thất bại')
    }
  }

  const handleToggleEnabled = async (row: TrackedChannel, enabled: boolean) => {
    try {
      await api.trackedChannels.update(row.id, {
        dataset,
        channel_id: row.channel_id,
        label: row.label,
        max_videos: row.max_videos,
        enabled,
      })
      load()
    } catch {
      message.error('Cập nhật thất bại')
    }
  }

  const columns = [
    { title: 'Kênh', dataIndex: 'channel_id', key: 'channel_id' },
    {
      title: 'Ghi chú / chủ đề', dataIndex: 'label', key: 'label',
      render: (value: string | null) => value || <Text type="secondary">—</Text>,
    },
    { title: 'Số video mới nhất/lượt', dataIndex: 'max_videos', key: 'max_videos', width: 170 },
    {
      title: 'Bật', dataIndex: 'enabled', key: 'enabled', width: 80,
      render: (value: boolean, row: TrackedChannel) => (
        <Switch checked={value} onChange={(checked) => handleToggleEnabled(row, checked)} />
      ),
    },
    {
      title: '', key: 'actions', width: 140,
      render: (_: unknown, row: TrackedChannel) => (
        <Space>
          <Button size="small" onClick={() => openEdit(row)}>Sửa</Button>
          <Popconfirm title="Xóa kênh này?" onConfirm={() => handleDelete(row.id)}>
            <Button size="small" danger>Xóa</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <DataTable<TrackedChannel>
        bordered={false}
        rowKey="id"
        columns={columns}
        dataSource={data}
        loading={loading}
        unit="kênh"
        extra={<Button type="primary" icon={<PlusOutlined />} onClick={openCreate}>Thêm kênh</Button>}
        filters={[
          { key: 'q', type: 'search', placeholder: 'Tìm kênh / ghi chú', width: 240 },
          { key: 'enabled', type: 'select', placeholder: 'Trạng thái', width: 150, options: [{ value: 'on', label: 'Đang bật' }, { value: 'off', label: 'Đang tắt' }] },
        ]}
        match={(r, f) => textMatch(f.q, r.channel_id, r.label) && (!f.enabled || (f.enabled === 'on') === r.enabled)}
      />
      <Modal
        title={editing ? 'Sửa kênh theo dõi' : 'Thêm kênh theo dõi'}
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        onOk={handleSubmit}
        destroyOnClose
      >
        <Form form={form} layout="vertical" initialValues={{ max_videos: 10, enabled: true }}>
          <Form.Item
            name="channel_id"
            label="Kênh YouTube"
            rules={[{ required: true, message: 'Nhập @handle, URL kênh hoặc ID kênh' }]}
          >
            <Input placeholder="VD: @vtv24, https://www.youtube.com/@vtv24 hoặc UCxxxxxxxxxxxxxxxxxxxxxx" />
          </Form.Item>
          <Form.Item name="label" label="Ghi chú / chủ đề (tùy chọn)">
            <Input placeholder="VD: tin tức — dùng làm chủ đề (category) của bình luận" />
          </Form.Item>
          <Form.Item name="max_videos" label="Số video mới nhất lấy mỗi lượt" rules={[{ required: true }]}>
            <InputNumber min={1} max={50} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="enabled" label="Bật" valuePropName="checked">
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

export default function CollectorConfig({ dataset }: { dataset: Dataset }) {
  return (
    <div>
      <SchedulerPanel dataset={dataset} />

      <Title level={5}>Từ khóa tìm kiếm (YouTube)</Title>
      <Text type="secondary" style={{ display: 'block', marginBottom: 16 }}>
        Tự động tìm video mới khớp từ khóa mỗi lượt chạy scheduler - chỉ tìm video đăng trong
        khoảng ngày cấu hình, chỉ hỗ trợ YouTube.
      </Text>
      <SearchQueriesPanel dataset={dataset} />

      <Title level={5} style={{ marginTop: 32 }}>Kênh theo dõi (YouTube)</Title>
      <Text type="secondary" style={{ display: 'block', marginBottom: 16 }}>
        Mỗi lượt lấy bình luận của các video mới nhất của kênh. Rẻ hơn tìm từ khóa rất nhiều
        (khoảng 2 unit + 1 unit/video, so với 100 unit/từ khóa) nên phù hợp để theo dõi đều các nguồn tin.
      </Text>
      <TrackedChannelsPanel dataset={dataset} />

      <Title level={5} style={{ marginTop: 32 }}>Video theo dõi cố định</Title>
      <Text type="secondary" style={{ display: 'block', marginBottom: 16 }}>
        Theo dõi liên tục 1 video cụ thể (YouTube hoặc TikTok) - không giới hạn thời gian như
        tìm theo từ khóa, phù hợp khi đã biết chính xác video cần theo dõi lâu dài.
      </Text>
      <TrackedVideosPanel dataset={dataset} />
    </div>
  )
}
