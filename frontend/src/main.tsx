import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { unstableSetRender } from 'antd'

// (Nam, T-57) antd v5 mặc định render message/notification/Modal.confirm kiểu React 18 -> trên React 19 các thông báo nổi
// (message.success/error...) KHÔNG hiện. Chỉ cho antd dùng createRoot của React 19 (thay cho gói @ant-design/v5-patch-for-react-19).
type RootHost = Element | DocumentFragment
const roots = new WeakMap<RootHost, ReturnType<typeof createRoot>>()
unstableSetRender((node, container) => {
  const root = roots.get(container) ?? createRoot(container)
  roots.set(container, root)
  root.render(node)
  return async () => {
    await new Promise((r) => setTimeout(r, 0))
    root.unmount()
    roots.delete(container)
  }
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
