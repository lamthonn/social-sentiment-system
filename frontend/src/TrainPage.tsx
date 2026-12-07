import { Tabs } from 'antd'
import Labeling from './Labeling'
import TrainCard from './TrainCard'

/** Mục "Training" của menu 1: gán nhãn rồi huấn luyện. Huấn luyện chỉ quản trị. */
export default function TrainPage({ isAdmin }: { isAdmin: boolean }) {
  return (
    <Tabs items={[
      { key: 'label', label: 'Gán nhãn', children: <Labeling isAdmin={isAdmin} /> },
      ...(isAdmin ? [{ key: 'train', label: 'Huấn luyện', children: <TrainCard /> }] : []),
    ]} />
  )
}
