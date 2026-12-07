import { Tabs } from 'antd'
import type { Dataset } from './api'
import CollectorConfig from './CollectorConfig'
import PostsTable from './PostsTable'
import VideosTab from './VideosTab'

/** Mục "Thu thập" của một menu. Mỗi menu thu thập vào bộ dữ liệu riêng (train hoặc predict). */
export default function CollectPage({ dataset, isAdmin }: { dataset: Dataset; isAdmin: boolean }) {
  return (
    <Tabs key={dataset} items={[
      { key: 'config', label: 'Job và cấu hình', children: <CollectorConfig dataset={dataset} /> },
      { key: 'videos', label: 'Video', children: <VideosTab dataset={dataset} /> },
      // dữ liệu thô chưa che PII -> chỉ quản trị (API /posts cũng chặn ở security_mw)
      ...(isAdmin ? [{ key: 'raw', label: 'Dữ liệu thô', children: <PostsTable dataset={dataset} /> }] : []),
    ]} />
  )
}
