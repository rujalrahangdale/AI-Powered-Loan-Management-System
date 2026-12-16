import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { login } from '../services/api'
import { getApiErrorMessage } from '../utils/apiError'

export default function LoginPage() {
  const [form, setForm] = useState({ email: '', password: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [tab, setTab] = useState('user')
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await login(form)
      const role = res.data.role || 'applicant'
      const isAdminRole = role === 'loan_officer' || role === 'branch_manager'

      if (tab === 'admin' && !isAdminRole) {
        setError('This account does not have admin access. Register as an admin or use the User login.')
        return
      }

      if (tab === 'user' && isAdminRole) {
        setError('This is an admin account. Select the Admin login to continue.')
        return
      }

      localStorage.setItem('token', res.data.access_token)
      localStorage.setItem('role', role)
      localStorage.setItem('user_name', res.data.name || '')
      navigate('/applications')
    } catch (err) {
      setError(getApiErrorMessage(err, 'Login failed'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="loan-login-page">
      <div className="loan-login-shell">
        <section className="loan-login-hero">
          <p className="loan-login-kicker">Secure Lending Workspace</p>
          <h1>LoanFlow Command Center</h1>
          <p className="loan-login-subtitle">
            Manage applications, verify documents, and make faster loan decisions from one trusted banking platform.
          </p>

          <div className="loan-login-highlights">
            <div className="loan-highlight-card">
              <span>Instant Pipeline View</span>
              <strong>Application status tracking in real time</strong>
            </div>
            <div className="loan-highlight-card">
              <span>Risk and Compliance Ready</span>
              <strong>Structured checks for faster underwriting</strong>
            </div>
            <div className="loan-highlight-card">
              <span>Role-based Access</span>
              <strong>Separate secure journeys for Users and Admins</strong>
            </div>
          </div>
        </section>

        <section className="card loan-login-card">
          <h2 className="loan-login-title">Loan Portal Login</h2>

          <div className="loan-role-tabs" role="tablist" aria-label="Login role selector">
            <button
              type="button"
              className={`loan-role-tab ${tab === 'user' ? 'active' : ''}`}
              onClick={() => setTab('user')}
            >
              User
            </button>
            <button
              type="button"
              className={`loan-role-tab ${tab === 'admin' ? 'active' : ''}`}
              onClick={() => setTab('admin')}
            >
              Admin
            </button>
          </div>

          <p className="loan-role-hint">
            {tab === 'admin' ? 'Loan officer and manager access' : 'Applicant and standard user access'}
          </p>

          {tab === 'admin' && (
            <div className="loan-admin-note">
              Admin login uses loan officer credentials. Register with admin code <strong>ADMIN2026</strong> to create an admin account.
            </div>
          )}

          {error && <div className="error-banner">{error}</div>}
          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label htmlFor="login-email">Email</label>
              <input type="email" value={form.email} id="login-email"
                onChange={e => setForm({ ...form, email: e.target.value })}
                required placeholder={tab === 'admin' ? 'admin@bank.com' : 'you@example.com'} />
            </div>
            <div className="form-group">
              <label htmlFor="login-password">Password</label>
              <input type="password" value={form.password} id="login-password"
                onChange={e => setForm({ ...form, password: e.target.value })}
                required placeholder="Enter secure password" />
            </div>
            <button type="submit" className="btn btn-primary loan-login-btn" disabled={loading}>
              {loading ? <span className="spinner" /> : tab === 'admin' ? 'Continue as Admin' : 'Continue to Dashboard'}
            </button>
          </form>

          <p className="loan-register-text">
            No account? <Link to="/register">Register here</Link>
          </p>

          <div className="loan-trust-row">
            <span>Bank-grade security</span>
            <span>JWT protected APIs</span>
            <span>Audit-ready actions</span>
          </div>
        </section>
      </div>
    </div>
  )
}
