import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './layouts/Layout'
import LoginPage from './pages/LoginPage'
import OrderPage from './pages/user/OrderPage'
import MyOrdersPage from './pages/user/MyOrdersPage'

// admin 화면은 /admin 에 들어올 때만 내려받는다
const AdminRoutes = lazy(() => import('./AdminRoutes'))

const userMenus = [
  { to: '/user/order', label: '주문하기' },
  { to: '/user/orders', label: '내 주문 내역' },
]

function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/login" replace />} />
      <Route path="/login" element={<LoginPage />} />

      <Route path="/user" element={<Layout menus={userMenus} />}>
        <Route index element={<Navigate to="order" replace />} />
        <Route path="order" element={<OrderPage />} />
        <Route path="orders" element={<MyOrdersPage />} />
      </Route>

      <Route
        path="/admin/*"
        element={
          <Suspense fallback={<p>불러오는 중…</p>}>
            <AdminRoutes />
          </Suspense>
        }
      />

      <Route path="*" element={<p>없는 페이지예요.</p>} />
    </Routes>
  )
}

export default App