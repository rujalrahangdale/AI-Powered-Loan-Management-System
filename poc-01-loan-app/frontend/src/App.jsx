import { BrowserRouter, Routes, Route, Navigate, Link, useNavigate, useLocation } from 'react-router-dom'
import PropTypes from 'prop-types'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import ApplicationsPage from './pages/ApplicationsPage'
import ApplicationDetailPage from './pages/ApplicationDetailPage'
import NewApplicationPage from './pages/NewApplicationPage'
import DashboardPage from './pages/DashboardPage'
import UnifiedAssistantPage from './pages/UnifiedAssistantPage'
import Phase5UnderwritingPage from './pages/Phase5UnderwritingPage'

function hasAdminRole() {
  const role = localStorage.getItem('role')
  return role === 'loan_officer' || role === 'branch_manager'
}

function Navbar() {
  const navigate = useNavigate()
  const location = useLocation() // re-reads localStorage on every route change so role-based links update immediately
  const token = localStorage.getItem('token')
  const isAdmin = hasAdminRole()

  const handleLogout = () => {
    localStorage.removeItem('token')
    localStorage.removeItem('role')
    navigate('/login')
  }

  if (!token) return null

  const isActive = (path) => location.pathname === path || location.pathname.startsWith(`${path}/`)

  return (
    <nav className="navbar">
      <div className="navbar-brand">
        <span className="brand-mark" aria-hidden="true">⌂</span>
        <strong>Loan App</strong>
      </div>
      <div className="navbar-links">
        <Link className={isActive('/applications') && !isActive('/applications/new') ? 'active' : ''} to="/applications">Applications</Link>
        <Link className={isActive('/applications/new') ? 'active' : ''} to="/applications/new">New Application</Link>
        {isAdmin && <Link className={isActive('/dashboard') ? 'active' : ''} to="/dashboard">Dashboard</Link>}
        {isAdmin && <Link className={isActive('/phase5') ? 'active' : ''} to="/phase5">Underwriting</Link>}
        <Link className={isActive('/assistant') ? 'active' : ''} to="/assistant">Assistant Hub</Link>
        <button className="btn btn-sm navbar-logout" onClick={handleLogout}>
          Logout
        </button>
      </div>
    </nav>
  )
}

function ProtectedRoute({ children }) {
  const token = localStorage.getItem('token')
  return token ? children : <Navigate to="/login" />
}

ProtectedRoute.propTypes = {
  children: PropTypes.node.isRequired,
}

function AdminRoute({ children }) {
  const token = localStorage.getItem('token')
  if (!token) return <Navigate to="/login" />
  return hasAdminRole() ? children : <Navigate to="/applications" />
}

AdminRoute.propTypes = {
  children: PropTypes.node.isRequired,
}

export default function App() {
  return (
    <BrowserRouter>
      <Navbar />
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/applications" element={<ProtectedRoute><ApplicationsPage /></ProtectedRoute>} />
        <Route path="/applications/new" element={<ProtectedRoute><NewApplicationPage /></ProtectedRoute>} />
        <Route path="/applications/:id" element={<ProtectedRoute><ApplicationDetailPage /></ProtectedRoute>} />
        <Route path="/dashboard" element={<AdminRoute><DashboardPage /></AdminRoute>} />
        <Route path="/phase5" element={<AdminRoute><Phase5UnderwritingPage /></AdminRoute>} />
        <Route path="/assistant" element={<ProtectedRoute><UnifiedAssistantPage /></ProtectedRoute>} />
        <Route path="/chatbot" element={<Navigate to="/assistant" replace />} />
        <Route path="/phase2" element={<Navigate to="/assistant" replace />} />
        <Route path="/phase4" element={<Navigate to="/assistant" replace />} />
        <Route path="/" element={<Navigate to="/applications" />} />
      </Routes>
    </BrowserRouter>
  )
}
