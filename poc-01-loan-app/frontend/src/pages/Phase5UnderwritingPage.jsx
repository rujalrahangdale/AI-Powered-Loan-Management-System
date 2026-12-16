import { useState } from 'react'
import { evaluatePhase5, getPhase5Report } from '../services/api'

function renderList(items) {
  if (!items || items.length === 0) return 'None'
  return items.join(', ')
}

export default function Phase5UnderwritingPage() {
  const [applicationId, setApplicationId] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [report, setReport] = useState(null)

  const runEvaluation = async () => {
    if (!applicationId.trim()) {
      setError('Enter an application ID first.')
      return
    }
    setLoading(true)
    setError('')
    try {
      const res = await evaluatePhase5(applicationId.trim())
      setReport(res.data?.report || null)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to run Phase 5 evaluation')
    } finally {
      setLoading(false)
    }
  }

  const loadLatestReport = async () => {
    if (!applicationId.trim()) {
      setError('Enter an application ID first.')
      return
    }
    setLoading(true)
    setError('')
    try {
      const res = await getPhase5Report(applicationId.trim())
      setReport(res.data?.report || null)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load Phase 5 report')
    } finally {
      setLoading(false)
    }
  }

  const snapshot = report?.app_snapshot || {}
  const risk = report?.risk_assessment || {}
  const compliance = report?.compliance_assessment || {}
  const decision = report?.decision || {}

  return (
    <div className="container">
      <h1 className="page-title">Phase 5 Underwriting</h1>
      <p style={{ marginTop: '-0.5rem', color: '#4a4a4a' }}>
        Supervisor-driven LangGraph pipeline with four specialized agents.
      </p>

      <div className="card" style={{ marginBottom: '1rem' }}>
        <h3 style={{ marginBottom: '0.75rem' }}>Run Evaluation</h3>
        <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
          <input
            type="number"
            min="1"
            value={applicationId}
            onChange={(e) => setApplicationId(e.target.value)}
            placeholder="Application ID"
            style={{ minWidth: 200 }}
          />
          <button className="btn" onClick={runEvaluation} disabled={loading}>
            {loading ? 'Running...' : 'Evaluate'}
          </button>
          <button className="btn" style={{ background: '#eee', color: '#1a1a1a' }} onClick={loadLatestReport} disabled={loading}>
            Load Latest Report
          </button>
        </div>
        {error && <div className="error-banner" style={{ marginTop: '0.8rem' }}>{error}</div>}
      </div>

      {report && (
        <>
          <div className="card" style={{ marginBottom: '1rem' }}>
            <h3>Application Snapshot</h3>
            <table>
              <tbody>
                <tr><td><strong>Application ID</strong></td><td>{snapshot.application_id}</td></tr>
                <tr><td><strong>Applicant</strong></td><td>{snapshot.applicant_name} (ID: {snapshot.applicant_id})</td></tr>
                <tr><td><strong>Loan Type</strong></td><td>{snapshot.loan_type}</td></tr>
                <tr><td><strong>Amount</strong></td><td>{snapshot.amount_requested}</td></tr>
                <tr><td><strong>Status</strong></td><td>{snapshot.status}</td></tr>
                <tr><td><strong>Credit Score</strong></td><td>{snapshot.credit_score ?? 'N/A'}</td></tr>
                <tr><td><strong>Annual Income</strong></td><td>{snapshot.annual_income}</td></tr>
                <tr><td><strong>Document Count</strong></td><td>{snapshot.document_count}</td></tr>
              </tbody>
            </table>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
            <div className="card">
              <h3>Risk Assessment</h3>
              <p><strong>Risk Level:</strong> {risk.risk_level}</p>
              <p><strong>Risk Score:</strong> {risk.risk_score}</p>
              <p><strong>DTI Ratio:</strong> {risk.dti_ratio}</p>
              <p><strong>Reasoning:</strong> {renderList(risk.reasoning)}</p>
            </div>

            <div className="card">
              <h3>Compliance Assessment</h3>
              <p><strong>Compliant:</strong> {String(compliance.compliant)}</p>
              <p><strong>Required Docs:</strong> {renderList(compliance.required_documents)}</p>
              <p><strong>Missing Docs:</strong> {renderList(compliance.missing_documents)}</p>
              <p><strong>Flags:</strong> {renderList(compliance.flags)}</p>
            </div>
          </div>

          <div className="card" style={{ marginBottom: '1rem' }}>
            <h3>Decision Maker</h3>
            <p><strong>Recommendation:</strong> {decision.recommendation}</p>
            <p><strong>Confidence:</strong> {decision.confidence}</p>
            <p><strong>Reasoning:</strong> {renderList(decision.reasoning)}</p>
            <p style={{ color: '#666', marginTop: '0.75rem' }}>
              Generated at: {report.generated_at}
            </p>
          </div>

          <div className="card">
            <h3>Supervisor Route Trace</h3>
            <p>{renderList(report.route_trace)}</p>
          </div>
        </>
      )}
    </div>
  )
}
