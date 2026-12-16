import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { listApplications } from '../services/api'

const STATUS_COLORS = {
  submitted: 'submitted',
  not_eligible: 'not_eligible',
  under_review: 'under_review',
  approved: 'approved',
  rejected: 'rejected',
  disbursed: 'disbursed',
}

export default function ApplicationsPage() {
  const [applications, setApplications] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [filters, setFilters] = useState({ status: '', loan_type: '' })
  const [totalCount, setTotalCount] = useState(0)

  const fetchApplications = async () => {
    setLoading(true)
    try {
      const params = {}
      if (filters.status) params.status = filters.status
      if (filters.loan_type) params.loan_type = filters.loan_type
      const res = await listApplications(params)
      const data = res.data
      if (data.items) {
        setApplications(data.items)
        setTotalCount(data.total_count)
      } else {
        setApplications(Array.isArray(data) ? data : [])
      }
    } catch (err) {
      setError('Failed to load applications')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchApplications() }, [filters])

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(amount)

  const activeCount = applications.filter(app => ['submitted', 'under_review'].includes(app.status)).length
  const approvedCount = applications.filter(app => app.status === 'approved').length
  const totalRequested = applications.reduce((sum, app) => sum + Number(app.amount_requested || 0), 0)

  let content = null
  if (loading) {
    content = <div style={{ textAlign: 'center', padding: '2rem' }}><span className="spinner" /></div>
  } else if (applications.length === 0) {
    content = (
      <p style={{ color: '#666', textAlign: 'center', padding: '2rem' }}>
        No applications found. <Link to="/applications/new">Submit one!</Link>
      </p>
    )
  } else {
    content = (
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Loan Type</th>
            <th>Amount</th>
            <th>Tenure</th>
            <th>Status</th>
            <th>Submitted</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          {applications.map(app => (
            <tr key={app.id}>
              <td>#{app.id}</td>
              <td style={{ textTransform: 'capitalize' }}>{app.loan_type}</td>
              <td>{formatCurrency(app.amount_requested)}</td>
              <td>{app.tenure_months} mo</td>
              <td>
                <span className={`badge badge-${STATUS_COLORS[app.status]}`}>
                  {app.status.replace('_', ' ')}
                </span>
              </td>
              <td>{new Date(app.submitted_at).toLocaleDateString('en-IN')}</td>
              <td>
                <Link to={`/applications/${app.id}`} className="btn btn-sm btn-primary">View</Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    )
  }

  return (
    <div className="container applications-page">
      <div className="page-hero">
        <div>
          <p className="eyebrow">Loan operations / portfolio</p>
          <h1 className="page-title" style={{ margin: 0 }}>Application pipeline</h1>
          <p className="page-subtitle">Monitor every request from submission through final decision.</p>
        </div>
        <Link to="/applications/new" className="btn btn-primary">＋ New Application</Link>
      </div>

      <div className="pipeline-stats" aria-label="Application summary">
        <div className="pipeline-stat"><span className="stat-icon">◈</span><div><strong>{totalCount || applications.length}</strong><span>Total applications</span></div></div>
        <div className="pipeline-stat"><span className="stat-icon cyan">↗</span><div><strong>{activeCount}</strong><span>Active reviews</span></div></div>
        <div className="pipeline-stat"><span className="stat-icon green">✓</span><div><strong>{approvedCount}</strong><span>Approved</span></div></div>
        <div className="pipeline-stat"><span className="stat-icon amber">₹</span><div><strong>{formatCurrency(totalRequested)}</strong><span>Visible request value</span></div></div>
      </div>

      <div className="card applications-panel">
        <div className="panel-heading">
          <div><h2>All applications</h2><span>Live portfolio view</span></div>
          <div className="panel-pulse"><span /> Updated just now</div>
        </div>
        <div className="filters application-filters">
          <select value={filters.status} onChange={e => setFilters({ ...filters, status: e.target.value })}>
            <option value="">All Statuses</option>
            <option value="submitted">Submitted</option>
            <option value="not_eligible">Not Eligible</option>
            <option value="under_review">Under Review</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
            <option value="disbursed">Disbursed</option>
          </select>
          <select value={filters.loan_type} onChange={e => setFilters({ ...filters, loan_type: e.target.value })}>
            <option value="">All Loan Types</option>
            <option value="personal">Personal</option>
            <option value="home">Home</option>
            <option value="auto">Auto</option>
          </select>
        </div>

        {error && <div className="error-banner">{error}</div>}
        {content}
      </div>
    </div>
  )
}
