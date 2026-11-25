import { useState, useEffect } from 'react'
import { Routes, Route, NavLink } from 'react-router-dom'
import Home from './pages/Home'
import MigrationStatus from './pages/MigrationStatus'
import Report from './pages/Report'
import Dashboard from './pages/Dashboard'
import History from './pages/History'
import Performance from './pages/Performance'
import KnowledgeBase from './pages/KnowledgeBase'
import Settings from './pages/Settings'
import About from './pages/About'
import axios from 'axios'

const NAV = [
  { to: '/',            icon: '⊞',  label: 'Dashboard',     exact: true },
  { to: '/migrate',     icon: '⚡',  label: 'New Migration' },
  { to: '/history',     icon: '🕓',  label: 'History' },
  { to: '/performance', icon: '📊',  label: 'Performance' },
  { to: '/knowledge',   icon: '📚',  label: 'Knowledge Base' },
  { to: '/settings',    icon: '⚙️',  label: 'Settings' },
  { to: '/about',       icon: 'ℹ️',   label: 'About Project' },
]

export default function App() {
  const [model, setModel] = useState('')
  const [open, setOpen] = useState(true)

  useEffect(() => {
    axios.get('/api/../health').then(r => setModel(r.data.model)).catch(() => {})
  }, [])

  return (
    <div className="flex h-screen bg-gray-950 text-gray-100 overflow-hidden">
      {/* Sidebar */}
      <aside className={`flex flex-col bg-gray-900 border-r border-gray-800 transition-all duration-300 shrink-0 ${open ? 'w-56' : 'w-16'}`}>
        {/* Logo */}
        <div className="flex items-center gap-3 px-4 py-5 border-b border-gray-800">
          <div className="w-8 h-8 bg-orange-500 rounded-lg flex items-center justify-center font-bold text-sm shrink-0">J</div>
          {open && (
            <div className="min-w-0">
              <div className="text-sm font-bold text-white leading-tight">JavaMigrate</div>
              <div className="text-xs text-orange-400">AI Agent</div>
            </div>
          )}
        </div>

        {/* Nav links */}
        <nav className="flex-1 px-2 py-4 space-y-0.5 overflow-y-auto">
          {NAV.map(n => (
            <NavLink key={n.to} to={n.to} end={n.exact}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all
                ${isActive
                  ? 'bg-orange-500/15 text-orange-400 font-medium'
                  : 'text-gray-400 hover:text-white hover:bg-gray-800'}`
              }>
              <span className="text-base shrink-0 w-5 text-center">{n.icon}</span>
              {open && <span className="truncate">{n.label}</span>}
            </NavLink>
          ))}
        </nav>

        {/* Model + collapse */}
        <div className="px-2 py-4 border-t border-gray-800 space-y-2">
          {open && model && (
            <div className="px-3 py-2 bg-gray-800 rounded-lg">
              <div className="text-xs text-gray-500">Active Model</div>
              <div className="text-xs text-orange-400 font-medium truncate mt-0.5">{model}</div>
            </div>
          )}
          <button onClick={() => setOpen(o => !o)}
            className="w-full flex items-center justify-center py-2 text-gray-600 hover:text-gray-300 rounded-lg hover:bg-gray-800 transition-all text-xs">
            {open ? '◀ Collapse' : '▶'}
          </button>
        </div>
      </aside>

      {/* Page content */}
      <main className="flex-1 overflow-y-auto">
        <Routes>
          <Route path="/"            element={<Dashboard />} />
          <Route path="/migrate"     element={<Home />} />
          <Route path="/history"     element={<History />} />
          <Route path="/performance" element={<Performance />} />
          <Route path="/knowledge"   element={<KnowledgeBase />} />
          <Route path="/settings"    element={<Settings />} />
          <Route path="/about"       element={<About />} />
          <Route path="/status/:jobId" element={<MigrationStatus />} />
          <Route path="/report/:jobId" element={<Report />} />
        </Routes>
      </main>
    </div>
  )
}
