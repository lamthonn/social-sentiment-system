import { useCallback, useEffect, useState } from 'react'
import { Button, Form, Input, Modal, Select, Switch, Tabs, Tag, message } from 'antd'
import { api, auditApi, ROLE_LABEL, type AuditItem, type Role, type UserInfo } from './api'
import DataTable, { textMatch, type FilterValues } from './DataTable'
import { fmtTime } from './ui'

const ROLE_OPTIONS = (Object.keys(ROLE_LABEL) as Role[]).map((r) => ({ value: r, label: ROLE_LABEL[r] }))

export default function Admin({ me }: { me: string }) {
  return <Tabs items={[
    { key: 'users', label: 'Người dùng', children: <Users me={me} /> },
    { key: 'audit', label: 'Nhật ký truy cập', children: <Audit /> },
  ]} />
}

function Users({ me }: { me: string }) {
  const [users, setUsers] = useState<UserInfo[]>([])
  const [open, setOpen] = useState(false)
  const [form] = Form.useForm()
  const load = () => api.users.list().then(setUsers).catch((e) => message.error(e.message))
  useEffect(() => { load() }, [])

  const update = async (id: number, body: Partial<{ role: Role; is_active: boolean; password: string }>) => {
    try { await api.users.update(id, body); message.success('Đã cập nhật'); load() } catch (e) { message.error((e as Error).message) }
  }
  const create = async () => {
    const v = await form.validateFields()
    try { await api.users.create(v); message.success('Đã tạo tài khoản'); setOpen(false); form.resetFields(); load() } catch (e) { message.error((e as Error).message) }
  }
  const resetPassword = (u: UserInfo) => {
    let pw = ''
    Modal.confirm({
      title: `Đặt mật khẩu mới cho ${u.username}`, okText: 'Lưu', cancelText: 'Hủy',
      content: <Input.Password placeholder="≥ 10 ký tự, có chữ và số" onChange={(e) => { pw = e.target.value }} />,
      onOk: () => update(u.id, { password: pw }),
    })
  }

  return (
    <>
      <DataTable<UserInfo> title="Tài khoản" rowKey="id" dataSource={users} unit="tài khoản"
        extra={<Button type="primary" onClick={() => setOpen(true)}>Thêm tài khoản</Button>}
        filters={[
          { key: 'q', type: 'search', placeholder: 'Tìm tên đăng nhập', width: 200 },
          { key: 'role', type: 'select', placeholder: 'Vai trò', options: ROLE_OPTIONS, width: 160 },
          { key: 'active', type: 'select', placeholder: 'Trạng thái', options: [{ value: 'on', label: 'Đang hoạt động' }, { value: 'off', label: 'Đã khóa' }], width: 160 },
        ]}
        match={(u, f) => textMatch(f.q, u.username) && (!f.role || u.role === f.role) && (!f.active || (f.active === 'on') === u.is_active)}
        columns={[
        { title: 'Tên đăng nhập', dataIndex: 'username', render: (v) => <>{v}{v === me && <Tag style={{ marginLeft: 6 }}>bạn</Tag>}</> },
        { title: 'Vai trò', dataIndex: 'role', render: (v: Role, u) => <Select value={v} options={ROLE_OPTIONS} style={{ width: 160 }} disabled={u.username === me} onChange={(role) => update(u.id, { role })} /> },
        { title: 'Hoạt động', dataIndex: 'is_active', render: (v: boolean, u) => <Switch checked={v} disabled={u.username === me} onChange={(is_active) => update(u.id, { is_active })} /> },
        { title: 'Tạo lúc', dataIndex: 'created_at', render: fmtTime },
        { title: '', key: 'act', fixed: 'right', render: (_, u) => <Button size="small" onClick={() => resetPassword(u)}>Đặt lại mật khẩu</Button> },
      ]} />
      <Modal title="Thêm tài khoản" open={open} onOk={create} onCancel={() => setOpen(false)} okText="Tạo" cancelText="Hủy">
        <Form form={form} layout="vertical" initialValues={{ role: 'viewer' }}>
          <Form.Item name="username" label="Tên đăng nhập" rules={[{ required: true, pattern: /^[a-z0-9._-]{3,32}$/, message: '3–32 ký tự a-z, 0-9, . _ -' }]}><Input /></Form.Item>
          <Form.Item name="password" label="Mật khẩu (≥ 10 ký tự, có chữ và số)" rules={[{ required: true, min: 10 }]}><Input.Password /></Form.Item>
          <Form.Item name="role" label="Vai trò"><Select options={ROLE_OPTIONS} /></Form.Item>
        </Form>
      </Modal>
    </>
  )
}

function Audit() {
  const [paging, setPaging] = useState({ page: 1, page_size: 50 })
  const [filters, setFilters] = useState<FilterValues>({})
  const [data, setData] = useState<{ items: AuditItem[]; total: number }>({ items: [], total: 0 })
  const [loading, setLoading] = useState(false)
  const load = useCallback(() => {
    setLoading(true)
    return auditApi.list({ page: paging.page, page_size: paging.page_size, username: filters.username as string | undefined,
      action: filters.action as string | undefined, failed_only: filters.failed_only ? true : undefined })
      .then(setData).catch((e) => message.error(e.message)).finally(() => setLoading(false))
  }, [paging, filters])
  useEffect(() => { load() }, [load])

  return (
    <DataTable<AuditItem> title="Nhật ký truy cập" rowKey="id" dataSource={data.items} loading={loading} size="small" unit="dòng"
      server={{ total: data.total, page: paging.page, pageSize: paging.page_size, onChange: (page, page_size) => setPaging({ page, page_size }) }}
      filterValues={filters} onFiltersChange={(f) => { setFilters(f); setPaging((p) => ({ ...p, page: 1 })) }}
      filters={[
        { key: 'username', type: 'search', placeholder: 'Tên đăng nhập', width: 180 },
        { key: 'action', type: 'search', placeholder: 'Thao tác (vd: login)', width: 200 },
        { key: 'failed_only', type: 'checkbox', label: 'Chỉ thao tác thất bại / bị từ chối' },
      ]}
      columns={[
        { title: 'Thời gian', dataIndex: 'at', width: 170, render: fmtTime },
        { title: 'Người dùng', dataIndex: 'username', width: 130 },
        { title: 'Thao tác', dataIndex: 'action', width: 160 },
        { title: 'Chi tiết', dataIndex: 'detail' },
        { title: 'IP', dataIndex: 'ip', width: 120 },
        { title: 'Kết quả', dataIndex: 'success', width: 100, render: (v) => (v ? <Tag color="green">OK</Tag> : <Tag color="red">Thất bại</Tag>) },
      ]} />
  )
}
