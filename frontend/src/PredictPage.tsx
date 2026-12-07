import { Tabs } from 'antd'
import type { Role } from './api'
import AnalysisPosts from './AnalysisPosts'
import Dashboard from './Dashboard'
import Pipeline from './Pipeline'
import Trends from './Trends'

const RANK: Record<Role, number> = { viewer: 0, analyst: 1, admin: 2 }

/** Mục "Dự đoán" của menu 2: kết quả cảm xúc, xu hướng, bài đã phân tích và nút chạy dự đoán. */
export default function PredictPage({ role }: { role: Role }) {
  const analyst = RANK[role] >= RANK.analyst
  return (
    <Tabs items={[
      { key: 'dashboard', label: 'Tổng quan cảm xúc', children: <Dashboard /> },
      { key: 'trends', label: 'Xu hướng', children: <Trends /> },
      ...(analyst ? [
        { key: 'analysis', label: 'Bài đã phân tích', children: <AnalysisPosts isAdmin={role === 'admin'} /> },
        { key: 'run', label: 'Chạy dự đoán', children: <Pipeline /> },
      ] : []),
    ]} />
  )
}
