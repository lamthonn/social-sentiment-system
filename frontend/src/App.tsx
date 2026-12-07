import { useEffect, useState } from 'react'
import { Button, ConfigProvider, Dropdown, Form, Input, Layout, Menu, Modal, Spin, Tag, Typography, message } from 'antd'
import {
  AuditOutlined, BarChartOutlined, ClearOutlined, DatabaseOutlined, ExperimentOutlined, LogoutOutlined, UnorderedListOutlined,
  UserOutlined,
} from '@ant-design/icons'
import viVN from 'antd/locale/vi_VN'
import { api, auth, ROLE_LABEL, type CurrentUser, type Role } from './api'
import Login from './Login'
import Models from './Models'
import Admin from './Admin'
import CollectPage from './CollectPage'
import CleanPage from './CleanPage'
import TrainPage from './TrainPage'
import PredictPage from './PredictPage'

const { Header, Sider, Content } = Layout
const RANK: Record<Role, number> = { viewer: 0, analyst: 1, admin: 2 }

// Hai menu cha (T-53): 1 = tạo model (dữ liệu train), 2 = dự đoán cảm xúc và xu hướng (dữ liệu predict).
// Mỗi màn hình kèm vai trò tối thiểu - khớp với quyền phía API (api/security_mw.py).
type Page = { key: string; label: string; icon: React.ReactNode; role: Role; group?: 'train' | 'predict' }
const PAGES: Page[] = [
  { key: 'train-collect', label: 'Thu thập', icon: <DatabaseOutlined />, role: 'analyst', group: 'train' },
  { key: 'train-clean', label: 'Làm sạch', icon: <ClearOutlined />, role: 'analyst', group: 'train' },
  { key: 'train-train', label: 'Training', icon: <ExperimentOutlined />, role: 'analyst', group: 'train' },
  { key: 'train-models', label: 'Danh sách model', icon: <UnorderedListOutlined />, role: 'viewer', group: 'train' },
  { key: 'pred-collect', label: 'Thu thập', icon: <DatabaseOutlined />, role: 'analyst', group: 'predict' },
  { key: 'pred-clean', label: 'Làm sạch', icon: <ClearOutlined />, role: 'analyst', group: 'predict' },
  { key: 'pred-predict', label: 'Dự đoán', icon: <BarChartOutlined />, role: 'viewer', group: 'predict' },
  { key: 'admin', label: 'Người dùng & nhật ký', icon: <AuditOutlined />, role: 'admin' },
]
const GROUPS = { train: '1 · Tạo model', predict: '2 · Dự đoán cảm xúc và xu hướng' }
const DEFAULT_PAGE = 'pred-predict'

export default function App() {
  const [user, setUser] = useState<CurrentUser | null>(null)
  const [checking, setChecking] = useState(!!auth.token)
  const [page, setPage] = useState(() => location.hash.slice(1) || DEFAULT_PAGE)
  const [pwOpen, setPwOpen] = useState(false)

  useEffect(() => {
    if (auth.token) api.me().then(setUser).catch(() => auth.set(null)).finally(() => setChecking(false))
    const onLogout = () => setUser(null)
    const onHash = () => setPage(location.hash.slice(1) || DEFAULT_PAGE) // nút Back/Forward, link trực tiếp
    window.addEventListener('sss-logout', onLogout)
    window.addEventListener('hashchange', onHash)
    return () => {
      window.removeEventListener('sss-logout', onLogout)
      window.removeEventListener('hashchange', onHash)
    }
  }, [])
  useEffect(() => { if (location.hash.slice(1) !== page) location.hash = page }, [page])

  if (checking) return <Spin style={{ marginTop: '40vh', width: '100%' }} />
  if (!user) return <ConfigProvider locale={viVN}><Login onLogin={setUser} /></ConfigProvider>

  const pages = PAGES.filter((p) => RANK[user.role] >= RANK[p.role])
  const current = pages.find((p) => p.key === page) ?? pages[0]
  const logout = () => { auth.set(null); setUser(null) }

  const isAdmin = user.role === 'admin'
  const content: Record<string, React.ReactNode> = {
    'train-collect': <CollectPage dataset="train" isAdmin={isAdmin} />,
    'train-clean': <CleanPage dataset="train" />,
    'train-train': <TrainPage isAdmin={isAdmin} />,
    'train-models': <Models isAdmin={isAdmin} />,
    'pred-collect': <CollectPage dataset="predict" isAdmin={isAdmin} />,
    'pred-clean': <CleanPage dataset="predict" />,
    'pred-predict': <PredictPage role={user.role} />,
    admin: <Admin me={user.username} />,
  }
  const menuItems = [
    ...(['train', 'predict'] as const).map((g) => ({
      type: 'group' as const, key: g, label: GROUPS[g],
      children: pages.filter((p) => p.group === g).map((p) => ({ key: p.key, icon: p.icon, label: p.label })),
    })).filter((g) => g.children.length),
    ...pages.filter((p) => !p.group).map((p) => ({ key: p.key, icon: p.icon, label: p.label })),
  ]

  return (
    <ConfigProvider locale={viVN} theme={{ token: { colorPrimary: '#2563eb', borderRadius: 8, fontSize: 14 } }}>
      <Layout style={{ minHeight: '100vh' }}>
        <Sider breakpoint="lg" collapsedWidth={0} theme="light" width={220} style={{ borderRight: '1px solid #eef0f3' }}>
          <div style={{ padding: '18px 20px', fontWeight: 600, lineHeight: 1.3 }}>Cảm xúc & xu hướng<br /><span style={{ fontWeight: 400, color: '#6b7280', fontSize: 12 }}>mạng xã hội tiếng Việt</span></div>
          <Menu mode="inline" selectedKeys={[current.key]} onClick={(e) => setPage(e.key)} style={{ borderInlineEnd: 0 }}
            items={menuItems} />
        </Sider>
        <Layout>
          <Header style={{ background: '#fff', padding: '0 24px', display: 'flex', alignItems: 'center', borderBottom: '1px solid #eef0f3' }}>
            <Typography.Title level={4} style={{ margin: 0, flex: 1 }}>{current.group ? `${GROUPS[current.group].split(' · ')[0]} · ${current.label}` : current.label}</Typography.Title>
            <Dropdown menu={{ items: [
              { key: 'pw', label: 'Đổi mật khẩu', onClick: () => setPwOpen(true) },
              { key: 'out', label: 'Đăng xuất', icon: <LogoutOutlined />, onClick: logout },
            ] }}>
              <Button type="text" icon={<UserOutlined />}>{user.username} <Tag style={{ marginLeft: 6 }}>{ROLE_LABEL[user.role]}</Tag></Button>
            </Dropdown>
          </Header>
          <Content style={{ padding: 24, background: '#f5f6f8' }}>{content[current.key]}</Content>
        </Layout>
      </Layout>
      <ChangePassword open={pwOpen} onClose={() => setPwOpen(false)} />
    </ConfigProvider>
  )
}

function ChangePassword({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [form] = Form.useForm()
  const submit = async () => {
    const v = await form.validateFields()
    try {
      await api.changePassword(v.old_password, v.new_password)
      message.success('Đã đổi mật khẩu')
      form.resetFields()
      onClose()
    } catch (e) { message.error((e as Error).message) }
  }
  return (
    <Modal title="Đổi mật khẩu" open={open} onOk={submit} onCancel={onClose} okText="Lưu" cancelText="Hủy" destroyOnHidden>
      <Form form={form} layout="vertical">
        <Form.Item name="old_password" label="Mật khẩu hiện tại" rules={[{ required: true }]}><Input.Password /></Form.Item>
        <Form.Item name="new_password" label="Mật khẩu mới (≥ 10 ký tự, có chữ và số)" rules={[{ required: true, min: 10 }]}><Input.Password /></Form.Item>
      </Form>
    </Modal>
  )
}
