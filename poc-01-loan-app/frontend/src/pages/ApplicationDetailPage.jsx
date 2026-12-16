import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { getApplication, updateStatus, getDocumentViewUrl } from '../services/api'

const STATUS_BADGE = {
  submitted: 'submitted',
  not_eligible: 'not_eligible',
  under_review: 'under_review',
  approved: 'approved',
  rejected: 'rejected',
  disbursed: 'disbursed',
}

const VALID_TRANSITIONS = {
  not_eligible: [],
  submitted: ['under_review'],
  under_review: ['approved', 'rejected'],
  approved: ['disbursed'],
  rejected: [],
  disbursed: [],
}

const DOCUMENT_LABELS = {
  pan_card: 'PAN Card',
  aadhaar_card: 'Aadhaar Card',
  salary_slip: 'Salary Slip',
  bank_statement: 'Bank Statement',
  id_proof: 'ID Proof',
  income_proof: 'Income Proof',
  property_docs: 'Property Documents',
  employment_letter: 'Employment Letter',
}

export default function ApplicationDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [app, setApp] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [statusUpdate, setStatusUpdate] = useState({ new_status: '', remarks: '' })
  const [updating, setUpdating] = useState(false)
  const [showStatusForm, setShowStatusForm] = useState(false)
  const [viewingDocument, setViewingDocument] = useState(null)

  const fetchApp = async () => {
    try {
      const res = await getApplication(id)
      setApp(res.data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load application')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchApp() }, [id])

  const handleStatusUpdate = async (e) => {
    e.preventDefault()
    setUpdating(true)
    try {
      await updateStatus(id, statusUpdate)
      await fetchApp()
      setShowStatusForm(false)
      setStatusUpdate({ new_status: '', remarks: '' })
    } catch (err) {
      setError(err.response?.data?.detail || 'Status update failed')
    } finally {
      setUpdating(false)
    }
  }

  const handleViewDocument = async (document) => {
    setViewingDocument(document.id)
    setError('')
    try {
      const response = await fetch(getDocumentViewUrl(id, document.id), {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
      })
      if (!response.ok) {
        const message = response.status === 404
          ? 'This document has no stored file preview. Upload it again to enable viewing.'
          : 'You need admin access to view this document.'
        throw new Error(message)
      }
      const blobUrl = URL.createObjectURL(await response.blob())
      window.open(blobUrl, '_blank', 'noopener,noreferrer')
      window.setTimeout(() => URL.revokeObjectURL(blobUrl), 60_000)
    } catch (err) {
      setError(err.message || 'Document preview unavailable')
    } finally {
      setViewingDocument(null)
    }
  }

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(amount)

  if (loading) return <div className="container" style={{ textAlign: 'center', marginTop: '4rem' }}><span className="spinner" /></div>
  if (error) return <div className="container"><div className="error-banner">{error}</div></div>
  if (!app) return null

  const allowedTransitions = VALID_TRANSITIONS[app.status] || []
  const isAdmin = ['loan_officer', 'branch_manager'].includes(localStorage.getItem('role'))

  return (
    <div className="container">
      <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1.5rem' }}>
        <button className="btn" onClick={() => navigate('/applications')}
                style={{ background: '#eee' }}>← Back</button>
        <h1 className="page-title" style={{ margin: 0 }}>Application #{app.id}</h1>
        <span className={`badge badge-${STATUS_BADGE[app.status]}`}>{app.status.replace('_', ' ')}</span>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '1rem' }}>
        <div>
          <div className="card">
            <h3 style={{ marginBottom: '1rem' }}>Loan Details</h3>
            <table>
              <thead>
                <tr>
                  <th scope="col">Field</th>
                  <th scope="col">Value</th>
                </tr>
              </thead>
              <tbody>
                <tr><td><strong>Loan Type</strong></td><td style={{ textTransform: 'capitalize' }}>{app.loan_type}</td></tr>
                <tr><td><strong>Amount Requested</strong></td><td>{formatCurrency(app.amount_requested)}</td></tr>
                <tr><td><strong>Tenure</strong></td><td>{app.tenure_months} months</td></tr>
                <tr><td><strong>Purpose</strong></td><td>{app.purpose}</td></tr>
                <tr><td><strong>Submitted</strong></td><td>{new Date(app.submitted_at).toLocaleString('en-IN')}</td></tr>
              </tbody>
            </table>
          </div>

          {app.applicant && (
            <div className="card">
              <h3 style={{ marginBottom: '1rem' }}>Applicant</h3>
              <table>
                <thead>
                  <tr>
                    <th scope="col">Field</th>
                    <th scope="col">Value</th>
                  </tr>
                </thead>
                <tbody>
                  <tr><td><strong>Name</strong></td><td>{app.applicant.name}</td></tr>
                  <tr><td><strong>Email</strong></td><td>{app.applicant.email}</td></tr>
                  <tr><td><strong>Phone</strong></td><td>{app.applicant.phone}</td></tr>
                  <tr><td><strong>Annual Income</strong></td><td>{formatCurrency(app.applicant.annual_income)}</td></tr>
                  <tr><td><strong>Credit Score</strong></td><td>{app.applicant.credit_score || 'N/A'}</td></tr>
                  <tr><td><strong>Employment</strong></td><td style={{ textTransform: 'capitalize' }}>{app.applicant.employment_status?.replace('_', ' ')}</td></tr>
                </tbody>
              </table>
            </div>
          )}

          <div className="card">
            <h3 style={{ marginBottom: '1rem' }}>Uploaded Documents</h3>
            {app.documents?.length > 0 ? (
              <table>
                <thead>
                  <tr>
                    <th scope="col">Type</th>
                    <th scope="col">File</th>
                    <th scope="col">Verified</th>
                    <th scope="col">Uploaded</th>
                    <th scope="col">Review</th>
                  </tr>
                </thead>
                <tbody>
                  {app.documents.map(doc => (
                    <tr key={doc.id}>
                      <td>{DOCUMENT_LABELS[doc.doc_type] || doc.doc_type.replace('_', ' ')}</td>
                      <td>{doc.file_name}</td>
                      <td>{doc.verified ? '✅' : '⏳'}</td>
                      <td>{new Date(doc.uploaded_at).toLocaleDateString('en-IN')}</td>
                      <td>
                        <div className="document-actions">
                          <button
                            type="button"
                            className="btn btn-sm btn-primary"
                            disabled={viewingDocument === doc.id}
                            onClick={() => handleViewDocument(doc)}
                          >
                            {viewingDocument === doc.id ? 'Opening...' : 'View'}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p style={{ color: '#666' }}>No documents uploaded for this demo application.</p>
            )}
          </div>
        </div>

        <div>
          <div className="card">
            <h3 style={{ marginBottom: '1rem' }}>Status History</h3>
            {app.status_history?.length === 0 ? (
              <p style={{ color: '#666' }}>No history yet</p>
            ) : (
              <ul className="timeline">
                {(app.status_history || []).map(h => (
                  <li key={h.id} className="timeline-item">
                    <span className={`badge badge-${STATUS_BADGE[h.new_status]}`} style={{ fontSize: '0.7rem' }}>
                      {h.new_status.replace('_', ' ')}
                    </span>
                    {h.old_status && (
                      <div style={{ fontSize: '0.75rem', color: '#888', marginTop: '0.2rem' }}>
                        from {h.old_status.replace('_', ' ')}
                      </div>
                    )}
                    <div style={{ fontSize: '0.8rem', color: '#555', marginTop: '0.2rem' }}>{h.changed_by}</div>
                    {h.remarks && <div style={{ fontSize: '0.8rem', color: '#333', marginTop: '0.2rem' }}><em>"{h.remarks}"</em></div>}
                    <div style={{ fontSize: '0.75rem', color: '#aaa', marginTop: '0.2rem' }}>
                      {new Date(h.changed_at).toLocaleString('en-IN')}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {allowedTransitions.length > 0 && isAdmin && (
            <div className="card">
              <h3 style={{ marginBottom: '1rem' }}>Update Status</h3>
              {!showStatusForm ? (
                <button className="btn btn-primary" onClick={() => setShowStatusForm(true)}>Update Status</button>
              ) : (
                <form onSubmit={handleStatusUpdate}>
                  {error && <div className="error-banner">{error}</div>}
                  <div className="form-group">
                    <label htmlFor="new-status">New Status</label>
                    <select value={statusUpdate.new_status}
                            id="new-status"
                            onChange={e => setStatusUpdate({ ...statusUpdate, new_status: e.target.value })}
                            required>
                      <option value="">Select status</option>
                      {allowedTransitions.map(s => (
                        <option key={s} value={s}>{s.replace('_', ' ')}</option>
                      ))}
                    </select>
                  </div>
                  <div className="form-group">
                    <label htmlFor="remarks">Remarks</label>
                    <textarea value={statusUpdate.remarks}
                              id="remarks"
                              onChange={e => setStatusUpdate({ ...statusUpdate, remarks: e.target.value })}
                              rows={3} placeholder="Optional remarks" />
                  </div>
                  <div style={{ display: 'flex', gap: '0.5rem' }}>
                    <button type="submit" className="btn btn-primary" disabled={updating}>
                      {updating ? <span className="spinner" /> : 'Update'}
                    </button>
                    <button type="button" className="btn" style={{ background: '#eee' }}
                            onClick={() => setShowStatusForm(false)}>Cancel</button>
                  </div>
                </form>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
