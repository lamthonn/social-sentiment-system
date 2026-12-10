import { useEffect, useState } from 'react'
import { Card, Select, Space, Tabs, Tag, Typography } from 'antd'
import { predictApi, type ModelChoice, type PredictedModel, type Role } from './api'
import AnalysisPosts from './AnalysisPosts'
import Dashboard from './Dashboard'
import Pipeline from './Pipeline'
import Trends from './Trends'
import { TASK_LABEL } from './ui'

const { Text } = Typography
const RANK: Record<Role, number> = { viewer: 0, analyst: 1, admin: 2 }

/** Mục "Dự đoán" của menu 2: kết quả cảm xúc, xu hướng, bài đã phân tích và nút chạy dự đoán.
 *  (Nam, T-58) Chọn mô hình để xem kết quả: mặc định là mô hình đang dùng; mô hình khác chỉ có khi đã chạy dự đoán bằng nó. */
export default function PredictPage({ role }: { role: Role }) {
  const analyst = RANK[role] >= RANK.analyst
  const [choice, setChoice] = useState<ModelChoice>({})
  const [models, setModels] = useState<PredictedModel[]>([])
  const [reload, setReload] = useState(0)
  useEffect(() => { predictApi.models().then(setModels).catch(() => setModels([])) }, [reload])

  const picker = (
    <ModelViewPicker models={models} value={choice} onChange={setChoice} />
  )
  return (
    <Tabs destroyOnHidden onChange={() => setReload((x) => x + 1)} items={[
      { key: 'dashboard', label: 'Tổng quan cảm xúc', children: <Space direction="vertical" size={16} style={{ width: '100%' }}>{picker}<Dashboard choice={choice} /></Space> },
      { key: 'trends', label: 'Xu hướng', children: <Trends /> },
      ...(analyst ? [
        { key: 'analysis', label: 'Bài đã phân tích', children: <Space direction="vertical" size={16} style={{ width: '100%' }}>{picker}<AnalysisPosts isAdmin={role === 'admin'} choice={choice} /></Space> },
        { key: 'run', label: 'Chạy dự đoán', children: <Pipeline /> },
      ] : []),
    ]} />
  )
}

/** Chọn mô hình để xem kết quả dự đoán (mỗi bài toán một mô hình). */
function ModelViewPicker({ models, value, onChange }: { models: PredictedModel[]; value: ModelChoice; onChange: (v: ModelChoice) => void }) {
  return (
    <Card size="small">
      <Space wrap size={[24, 8]}>
        <Text type="secondary">Xem kết quả của mô hình:</Text>
        {(['sentiment', 'emotion'] as const).map((task) => {
          const key = task === 'sentiment' ? 'sentiment_run' : 'emotion_run'
          const list = models.filter((m) => m.task === task && !m.selected)
          const cur = models.find((m) => m.task === task && m.selected)
          return (
            <Space key={task}>
              <Text>{TASK_LABEL[task].split(' (')[0]}:</Text>
              <Select style={{ width: 340 }} value={value[key] ?? ''} popupMatchSelectWidth={false}
                onChange={(v) => onChange({ ...value, [key]: v || undefined })}
                options={[
                  { value: '', label: <Space size={4}><Tag color="green">mặc định</Tag>{cur ? `${cur.model_name} (v${cur.version})` : 'mô hình đang dùng'}{cur ? <Text type="secondary">· {cur.predicted.toLocaleString('vi-VN')} bài</Text> : null}</Space> },
                  ...list.map((m) => ({ value: m.run_code, label: <Space size={4}>{m.model_name} (v{m.version})<Text type="secondary">· {m.predicted.toLocaleString('vi-VN')} bài</Text></Space> })),
                ]} />
            </Space>
          )
        })}
      </Space>
    </Card>
  )
}
