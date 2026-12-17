import { useState } from 'react'
import { BookOpen, Code2, History as HistoryIcon, LayoutDashboard, LogOut, PanelLeftClose, PanelLeftOpen, Settings as Cog, TrendingUp } from 'lucide-react'
import { NavLink, Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { useAuth } from './auth'
import { ErrorBoundary, ErrorBox, Loading } from './components/ui'
import AuthPage from './pages/AuthPage'
import { Dashboard, History, Progress } from './pages/Insights'
import Notebook from './pages/Notebook'
import Problems from './pages/Problems'
import Settings from './pages/Settings'
import Workspace from './pages/Workspace'

const NAV = [['/', 'Dashboard', LayoutDashboard], ['/problems', 'Coding Problems', Code2], ['/notebook', 'My Notebook', BookOpen], ['/progress', 'Learning Progress', TrendingUp], ['/history', 'Learning History', HistoryIcon], ['/settings', 'Profile and Settings', Cog]]

function Shell() {
  const { user, logout, error, retry } = useAuth()
  const { pathname } = useLocation()
  const [collapsed, setCollapsed] = useState(() => { try { return localStorage.getItem('ll_sidebar') === '1' } catch { return false } })
  const toggle = () => setCollapsed((c) => { try { localStorage.setItem('ll_sidebar', c ? '0' : '1') } catch { /* preference only */ } return !c })
  if (error) return <ErrorBox message={error} onRetry={retry} />
  if (user === undefined) return <Loading />
  if (!user) return <Navigate to="/login" replace />
  return (
    <div className={`shell ${collapsed ? 'collapsed' : ''}`}>
      <nav className="side" aria-label="Main">
        <div className="brand">
          <strong>LearnLoop</strong>
          <button className="icon toggle" onClick={toggle} aria-expanded={!collapsed} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}>
            {collapsed ? <PanelLeftOpen size={17} /> : <PanelLeftClose size={17} />}
          </button>
        </div>
        {NAV.map(([to, label, Icon]) => <NavLink key={to} to={to} end={to === '/'} title={label}><Icon size={17} /><span>{label}</span></NavLink>)}
        <button className="link logout" onClick={logout} aria-label="Log out"><LogOut size={17} /><span>Log out</span></button>
      </nav>
      <main>
        {user.is_demo && (
          <div className="mock row" role="note">
            <span><b>Demo account.</b> The data here is sample data and is deleted when you log out.</span>
            <button className="link push" onClick={logout}>Exit demo</button>
          </div>
        )}
        <ErrorBoundary key={pathname}><Outlet /></ErrorBoundary>
      </main>
    </div>
  )
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<AuthPage key="in" />} />
      <Route path="/register" element={<AuthPage key="up" register />} />
      <Route element={<Shell />}>
        <Route index element={<Dashboard />} />
        <Route path="problems" element={<Problems />} />
        <Route path="problems/:id" element={<Workspace />} />
        <Route path="notebook" element={<Notebook />} />
        <Route path="progress" element={<Progress />} />
        <Route path="history" element={<History />} />
        <Route path="settings" element={<Settings />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
