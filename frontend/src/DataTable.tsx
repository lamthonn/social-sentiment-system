// (Nam, T-58) Bảng dùng chung cho mọi màn hình: tiêu đề + nút thao tác (header), thanh lọc, phân trang.
// Hai chế độ phân trang:
//   - phía máy khách (mặc định): truyền cả danh sách, lọc bằng `match`, bảng tự chia trang;
//   - phía server: truyền `server={{ total, page, pageSize, onChange }}`, lọc ở server qua `onFiltersChange`.
// Xem chi tiết một dòng: dùng `viewColumn(...)` (icon mắt ở cột cuối, mở modal) thay cho dấu "+" mở rộng dòng.
import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { Button, Card, Checkbox, Input, Select, Space, Table, Tooltip, Typography } from 'antd'
import type { TableProps } from 'antd'
import type { ColumnType } from 'antd/es/table'
import { ClearOutlined, EyeOutlined } from '@ant-design/icons'

const { Text } = Typography

export type FilterValue = string | string[] | boolean | undefined
export type FilterValues = Record<string, FilterValue>
export type FilterOption = { value: string; label: ReactNode }

export type FilterDef =
  | { key: string; type: 'search'; placeholder: string; width?: number }
  | { key: string; type: 'select'; placeholder: string; options: FilterOption[]; width?: number; multiple?: boolean; allowClear?: boolean }
  | { key: string; type: 'checkbox'; label: ReactNode }

export interface ServerPaging {
  total: number
  page: number
  pageSize: number
  onChange: (page: number, pageSize: number) => void
}

export interface DataTableProps<T> extends Omit<TableProps<T>, 'title' | 'pagination' | 'footer'> {
  /** Tiêu đề bảng (header). Không có tiêu đề và không có `extra` thì bỏ header. */
  title?: ReactNode
  /** Nút / thao tác ở góc phải header. */
  extra?: ReactNode
  /** Ghi chú dưới header. */
  description?: ReactNode
  filters?: FilterDef[]
  /** Giá trị lọc (điều khiển từ ngoài). Không truyền thì bảng tự giữ. */
  filterValues?: FilterValues
  defaultFilterValues?: FilterValues
  onFiltersChange?: (values: FilterValues) => void
  /** Lọc phía máy khách: trả true nếu dòng khớp bộ lọc. */
  match?: (row: T, values: FilterValues) => boolean
  /** Phân trang phía server. Không truyền = phân trang phía máy khách. */
  server?: ServerPaging
  pageSize?: number
  /** Đơn vị hiển thị ở "Tổng N ..." */
  unit?: string
  /** Bọc trong Card (mặc định) hay hiển thị trơn (dùng trong modal / tab đã có khung). */
  bordered?: boolean
  /** Nội dung chèn bên phải thanh lọc (VD: nút làm sạch, ghi chú). */
  toolbar?: ReactNode
}

const isEmpty = (v: FilterValue) => v === undefined || v === '' || v === false || (Array.isArray(v) && v.length === 0)

export default function DataTable<T extends object>({
  title, extra, description, filters, filterValues, defaultFilterValues, onFiltersChange, match, server,
  pageSize: defaultPageSize = 10, unit = 'dòng', bordered = true, toolbar, dataSource, size = 'middle', scroll, ...rest
}: DataTableProps<T>) {
  const [inner, setInner] = useState<FilterValues>(defaultFilterValues ?? {})
  const values = filterValues ?? inner
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(defaultPageSize)
  // ô tìm kiếm: giữ chữ đang gõ riêng, chỉ áp dụng khi Enter / bấm kính lúp
  const [typing, setTyping] = useState<Record<string, string>>({})

  const setValues = (patch: FilterValues) => {
    const next = { ...values, ...patch }
    if (filterValues === undefined) setInner(next)
    setPage(1)  // chế độ server: bên gọi tự về trang 1 trong onFiltersChange
    onFiltersChange?.(next)
  }
  // bộ lọc bắt buộc có giá trị (select allowClear=false, VD sắp xếp) không bị xóa và không tính là "đang lọc"
  const fixed = (f: FilterDef) => f.type === 'select' && f.allowClear === false
  const clearAll = () => {
    const next: FilterValues = Object.fromEntries((filters ?? []).filter(fixed).map((f) => [f.key, values[f.key]]))
    setTyping({})
    if (filterValues === undefined) setInner(next)
    setPage(1)  // chế độ server: bên gọi tự về trang 1 trong onFiltersChange
    onFiltersChange?.(next)
  }

  const rows = useMemo(() => {
    const list = (dataSource ?? []) as T[]
    return match ? list.filter((r) => match(r, values)) : list
  }, [dataSource, match, values])

  // số dòng giảm (lọc / xóa) -> không để trang hiện tại vượt quá số trang
  useEffect(() => {
    if (server) return
    const last = Math.max(1, Math.ceil(rows.length / pageSize))
    if (page > last) setPage(last)
  }, [rows.length, pageSize, page, server])

  const active = (filters ?? []).some((f) => !fixed(f) && !isEmpty(values[f.key]))
  const total = server ? server.total : rows.length

  const filterBar = (filters?.length || toolbar) ? (
    <Space wrap style={{ marginBottom: 12, width: '100%', justifyContent: 'space-between' }}>
      <Space wrap>
        {filters?.map((f) => {
          if (f.type === 'search') {
            return (
              <Input.Search key={f.key} allowClear placeholder={f.placeholder} style={{ width: f.width ?? 260 }}
                value={typing[f.key] ?? (values[f.key] as string | undefined) ?? ''}
                onChange={(e) => {
                  setTyping((t) => ({ ...t, [f.key]: e.target.value }))
                  if (!e.target.value && values[f.key]) setValues({ [f.key]: undefined })  // bấm nút xóa
                }}
                onSearch={(v) => setValues({ [f.key]: v.trim() || undefined })} />
            )
          }
          if (f.type === 'select') {
            return (
              <Select key={f.key} allowClear={f.allowClear ?? true} placeholder={f.placeholder} style={{ minWidth: f.width ?? 180 }}
                mode={f.multiple ? 'multiple' : undefined} maxTagCount="responsive" options={f.options} listHeight={384}
                value={values[f.key] as string | string[] | undefined}
                onChange={(v) => setValues({ [f.key]: v as FilterValue })} />
            )
          }
          return (
            <Checkbox key={f.key} checked={!!values[f.key]} onChange={(e) => setValues({ [f.key]: e.target.checked || undefined })}>
              {f.label}
            </Checkbox>
          )
        })}
        {active && <Button size="small" type="link" icon={<ClearOutlined />} onClick={clearAll}>Xóa bộ lọc</Button>}
      </Space>
      {toolbar}
    </Space>
  ) : null

  const table = (
    <>
      {description && <Text type="secondary" style={{ display: 'block', marginBottom: 12 }}>{description}</Text>}
      {filterBar}
      <Table<T>
        size={size}
        scroll={scroll ?? { x: true }}  // x: true -> chữ dài tự xuống dòng, bảng rộng thì cuộn ngang
        dataSource={server ? dataSource : rows}
        pagination={{
          current: server ? server.page : page,
          pageSize: server ? server.pageSize : pageSize,
          total,
          showSizeChanger: true,
          pageSizeOptions: [10, 20, 50, 100],
          hideOnSinglePage: !server && total <= Math.min(10, pageSize),
          showTotal: (t) => `Tổng ${t.toLocaleString('vi-VN')} ${unit}`,
          locale: { items_per_page: '/ trang', jump_to: 'Đến', page: 'trang', prev_page: 'Trang trước', next_page: 'Trang sau', prev_5: '5 trang trước', next_5: '5 trang sau' },
          onChange: (p, ps) => {
            if (server) server.onChange(ps !== server.pageSize ? 1 : p, ps)
            else { setPage(ps !== pageSize ? 1 : p); setPageSize(ps) }
          },
        }}
        locale={{ emptyText: active ? 'Không có dòng nào khớp bộ lọc' : 'Chưa có dữ liệu' }}
        {...rest}
      />
    </>
  )

  if (!bordered) {
    return (
      <div>
        {(title || extra) && (
          <Space style={{ width: '100%', justifyContent: 'space-between', marginBottom: 8 }} wrap>
            {title ? <Text strong>{title}</Text> : <span />}
            {extra}
          </Space>
        )}
        {table}
      </div>
    )
  }
  return <Card size="small" title={title} extra={extra}>{table}</Card>
}

/** Cột cuối: icon mắt mở modal xem chi tiết dòng. `extra` = nút thao tác thêm đặt trước icon; `hidden` = dòng không có chi tiết. */
export function viewColumn<T>(onView: (row: T) => void, opts: { tip?: string; extra?: (row: T) => ReactNode; hidden?: (row: T) => boolean } = {}): ColumnType<T> {
  const tip = opts.tip ?? 'Xem chi tiết'
  return {
    title: '', key: '__view', fixed: 'right', align: 'right', width: opts.extra ? 150 : 56,
    render: (_: unknown, row: T) => (opts.hidden?.(row) ? null : (
      <Space size={4}>
        {opts.extra?.(row)}
        <Tooltip title={tip}><Button type="text" size="small" icon={<EyeOutlined />} onClick={() => onView(row)} aria-label={tip} /></Tooltip>
      </Space>
    )),
  }
}

/** So khớp chuỗi tìm kiếm không phân biệt hoa thường / dấu cách thừa. */
export const textMatch = (needle: FilterValue, ...hay: (string | null | undefined)[]) => {
  if (!needle || typeof needle !== 'string') return true
  const n = needle.toLowerCase().trim()
  return hay.some((h) => (h ?? '').toLowerCase().includes(n))
}
