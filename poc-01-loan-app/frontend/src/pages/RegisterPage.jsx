import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { register } from '../services/api'
import { getApiErrorMessage } from '../utils/apiError'

export default function RegisterPage() {
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [adminCode, setAdminCode] = useState('')
  const [isAdmin, setIsAdmin] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const payload = { ...form }
      if (isAdmin && adminCode) payload.admin_code = adminCode
      await register(payload)
      navigate('/login')
    } catch (err) {
      setError(getApiErrorMessage(err, 'Registration failed'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container" style={{ maxWidth: 420, marginTop: '4rem' }}>
      <div className="card">
        <h2 style={{ marginBottom: '1.5rem', color: '#1a237e' }}>🏦 Register</h2>
        {error && <div className="error-banner">{error}</div>}
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label htmlFor="register-name">Full Name</label>
            <input type="text" value={form.name} id="register-name"
              onChange={e => setForm({ ...form, name: e.target.value })}
              required placeholder="Priya Sharma" />
          </div>
          <div className="form-group">
            <label htmlFor="register-email">Email</label>
            <input type="email" value={form.email} id="register-email"
              onChange={e => setForm({ ...form, email: e.target.value })}
              required placeholder="you@example.com" />
          </div>
          <div className="form-group">
            <label htmlFor="register-password">Password</label>
            <input type="password" value={form.password} id="register-password"
              onChange={e => setForm({ ...form, password: e.target.value })}
              required placeholder="Min 8 chars, 1 uppercase, 1 digit" />
          </div>

          {/* Admin registration toggle */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: '1rem' }}>
            <input type="checkbox" id="is-admin" checked={isAdmin} onChange={e => setIsAdmin(e.target.checked)} />
            <label htmlFor="is-admin" style={{ fontSize: '0.88rem', color: '#555', cursor: 'pointer' }}>
              Register as Admin (loan officer)
            </label>
          </div>

          {isAdmin && (
            <div className="form-group">
              <label htmlFor="admin-code">Admin Code</label>
              <input type="password" value={adminCode} id="admin-code"
                onChange={e => setAdminCode(e.target.value)}
                placeholder="Enter admin registration code" />
            </div>
          )}

          <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
            {loading ? <span className="spinner" /> : isAdmin ? 'Register as Admin' : 'Register'}
          </button>
        </form>
        <p style={{ marginTop: '1rem', textAlign: 'center', fontSize: '0.9rem' }}>
          Have an account? <Link to="/login">Login here</Link>
        </p>
      </div>
    </div>
  )
}
