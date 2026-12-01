import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import './Layout.css'

function Layout({ menus }) {
   const { account, logout } = useAuth()
  return (
    <div className="layout">
      <nav className="layout-nav">
        <strong className="layout-logo">FreshFlow</strong>
        {menus.map((m) => (
          <NavLink key={m.to} to={m.to} end={m.end}>
            {m.label}
          </NavLink>
        ))}
        <div className="layout-user">
          <span>{account.client_name ?? '관리자'} · {account.name}</span>
          <button type="button" onClick={logout}>로그아웃</button>
        </div>
      </nav>
      <main className="layout-main">
        <Outlet />
      </main>
    </div>
  )
}

export default Layout