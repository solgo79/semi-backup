import { NavLink, Outlet } from 'react-router-dom'
import './Layout.css'

function Layout({ menus }) {
  return (
    <div className="layout">
      <nav className="layout-nav">
        <strong className="layout-logo">FreshFlow</strong>
        {menus.map((m) => (
          <NavLink key={m.to} to={m.to} end={m.end}>
            {m.label}
          </NavLink>
        ))}
      </nav>
      <main className="layout-main">
        <Outlet />
      </main>
    </div>
  )
}

export default Layout