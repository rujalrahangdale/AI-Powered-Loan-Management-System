import { useState, useEffect } from 'react'
import { getDashboardSummary } from '../services/api'

export default function DashboardPage() {
  const [summary, setSummary] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchSummary = async () => {
    setLoading(true)
    try {
      const res = await getDashboardSummary()
      setSummary(res.data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load dashboard')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchSummary() }, [])

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(amount)

  if (loading) return <div className="container" style={{ textAlign: 'center', marginTop: '4rem' }}><span className="spinner" /></div>
  if (error) return <div className="container"><div className="error-banner">{error}</div></div>
  if (!summary) return null

  return (
    <div className="container">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <h1 className="page-title" style={{ margin: 0 }}>Dashboard</h1>
        <button className="btn" style={{ background: '#eee' }} onClick={fetchSummary}>🔄 Refresh</button>
      </div>

      <div className="stats-grid" style={{ marginBottom: '1.5rem' }}>
        <div className="stat-card">
          <div className="stat-number">{summary.total_applications}</div>
          <div className="stat-label">Total Applications</div>
        </div>
        <div className="stat-card">
          <div className="stat-number" style={{ fontSize: '1.4rem' }}>{formatCurrency(summary.total_amount_requested)}</div>
          <div className="stat-label">Total Amount Requested</div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
        <div className="card">
          <h3 style={{ marginBottom: '1rem' }}>Applications by Status</h3>
          <table>
            <thead><tr><th>Status</th><th>Count</th></tr></thead>
            <tbody>
              {Object.entries(summary.by_status || {}).map(([status, count]) => (
                <tr key={status}>
                  <td>
                    <span className={`badge badge-${status}`}>{status.replace('_', ' ')}</span>
                  </td>
                  <td><strong>{count}</strong></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="card">
          <h3 style={{ marginBottom: '1rem' }}>Applications by Loan Type</h3>
          <table>
            <thead><tr><th>Loan Type</th><th>Count</th></tr></thead>
            <tbody>
              {Object.entries(summary.by_loan_type || {}).map(([lt, count]) => (
                <tr key={lt}>
                  <td style={{ textTransform: 'capitalize' }}>{lt}</td>
                  <td><strong>{count}</strong></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
