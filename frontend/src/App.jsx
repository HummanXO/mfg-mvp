import React from 'react'
import { Link, Route, Routes, useLocation } from 'react-router-dom'
import LotsPage from './pages/LotsPage'
import LotDetailPage from './pages/LotDetailPage'
import TasksPage from './pages/TasksPage'

const NavLink = ({ to, children }) => {
  const { pathname } = useLocation()
  const active = pathname === to || pathname.startsWith(`${to}/`)
  return (
    <Link className={`nav-link ${active ? 'active' : ''}`} to={to}>
      {children}
    </Link>
  )
}

function App() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div style={{ fontWeight: 800, fontSize: 18, marginBottom: 16 }}>Flow Control</div>
        <NavLink to="/">Lots</NavLink>
        <NavLink to="/tasks">Tasks</NavLink>
      </aside>
      <main className="content">
        <Routes>
          <Route path="/" element={<LotsPage />} />
          <Route path="/lot/:id" element={<LotDetailPage />} />
          <Route path="/tasks" element={<TasksPage />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
