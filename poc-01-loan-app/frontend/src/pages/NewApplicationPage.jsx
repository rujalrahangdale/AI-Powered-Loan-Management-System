import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { createApplication, listApplicants, createApplicant, uploadDocument, getCurrentUser, listApplications } from '../services/api'

// Eligibility: 60× monthly income (5 years salary), capped per loan type.
const LOAN_TYPE_CAP = { personal: 1500000, home: 10000000 }
const RATE_MAP = { personal: 12, home: 8.5 } // annual % for EMI preview
const MINIMUM_ANNUAL_INCOME = 300000
const PAN_PATTERN = /^[A-Z]{5}[0-9]{4}[A-Z]$/
const REPAYMENT_CAPACITY_RATIO = { salaried: 0.50, self_employed: 0.45, unemployed: 0.25 }
const REQUIRED_DEMO_DOCS = [
  { key: 'pan_card', label: 'PAN Card' },
  { key: 'aadhaar_card', label: 'Aadhaar Card' },
  { key: 'salary_slip', label: 'Salary Slip' },
  { key: 'bank_statement', label: 'Bank Statement' },
]

function calcEligibility(annualIncome, loanType) {
  if (!annualIncome || annualIncome <= 0) return 0
  const raw = (annualIncome / 12) * 60
  return Math.min(raw, LOAN_TYPE_CAP[loanType] || 1500000)
}

function calcEMI(principal, annualRate, months) {
  if (!principal || !months) return 0
  const r = annualRate / 12 / 100
  if (r === 0) return principal / months
  return (principal * r * Math.pow(1 + r, months)) / (Math.pow(1 + r, months) - 1)
}

function findMinimumAffordableTenure(principal, annualRate, maxAffordableEmi) {
  if (!principal || !maxAffordableEmi || calcEMI(principal, annualRate, 360) > maxAffordableEmi) return null
  for (let months = 6; months <= 360; months += 1) {
    if (calcEMI(principal, annualRate, months) <= maxAffordableEmi) return months
  }
  return null
}

const fmt = (n) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n)

function getLoggedInEmail() {
  try {
    const token = localStorage.getItem('token')
    if (!token) return ''
    const payload = JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')))
    return payload.sub || ''
  } catch {
    return ''
  }
}

function getLoggedInName(email) {
  const storedName = localStorage.getItem('user_name')
  if (storedName) return storedName
  const localPart = email.split('@')[0].replace(/[._-]+/g, ' ').trim()
  return localPart.replace(/\b\w/g, letter => letter.toUpperCase())
}

function generateCreditScorePreview(annualIncome, employmentStatus) {
  const income = Number(annualIncome)
  if (!income) return ''
  const incomeComponent = Math.min(180, Math.floor(income / 1000))
  const employmentComponent = { salaried: 25, self_employed: 10, unemployed: -40 }[employmentStatus] || 0
  return Math.max(300, Math.min(850, 540 + incomeComponent + employmentComponent))
}

export default function NewApplicationPage() {
  const navigate = useNavigate()
  const [applicants, setApplicants] = useState([])
  const [step, setStep] = useState('select') // 'select' | 'new_applicant' | 'application' | 'documents'
  const [selectedApplicant, setSelectedApplicant] = useState(null)
  const [createdApplication, setCreatedApplication] = useState(null)
  const [documentFiles, setDocumentFiles] = useState({})
  const [panNumber, setPanNumber] = useState('')
  const [aadhaarNumber, setAadhaarNumber] = useState('')
  const [repaymentRiskAcknowledged, setRepaymentRiskAcknowledged] = useState(false)
  const [errors, setErrors] = useState({})
  const [loading, setLoading] = useState(false)
  const [apiError, setApiError] = useState('')
  const [currentUser, setCurrentUser] = useState(null)
  const [existingLoans, setExistingLoans] = useState([])
  const isUser = localStorage.getItem('role') === 'applicant'

  const [applicantForm, setApplicantForm] = useState({
    name: '', email: '', phone: '', credit_score: '', annual_income: '', employment_status: 'salaried'
  })

  const [appForm, setAppForm] = useState({
    loan_type: 'personal', amount_requested: '', tenure_months: ''
  })

  useEffect(() => {
    if (isUser) {
      const tokenEmail = getLoggedInEmail()
      Promise.allSettled([getCurrentUser(), listApplicants(), listApplications()]).then(results => {
        const userResult = results[0]
        const applicantsResult = results[1]
        const applicationsResult = results[2]
        const user = userResult.status === 'fulfilled' ? userResult.value.data : { email: tokenEmail, name: '' }
        const availableApplicants = applicantsResult.status === 'fulfilled' ? applicantsResult.value.data : []
        const ownApplicant = availableApplicants.find(applicant => applicant.email.toLowerCase() === user.email.toLowerCase())
        setCurrentUser(user)
        setApplicants(ownApplicant ? [ownApplicant] : [])
        setExistingLoans(applicationsResult.status === 'fulfilled' ? applicationsResult.value.data.items || [] : [])
        if (ownApplicant) {
          setSelectedApplicant(ownApplicant)
          setStep('application')
        } else {
          const email = user.email || tokenEmail
          setApplicantForm(form => ({ ...form, name: user.name || getLoggedInName(email), email }))
          setStep('new_applicant')
        }
        if (userResult.status === 'rejected' && applicantsResult.status === 'rejected') {
          setApiError('Unable to load your account profile. Please refresh and try again.')
        }
      })
    } else {
      listApplicants().then(res => setApplicants(res.data)).catch(() => {})
    }
  }, [isUser])

  const eligibleLimit = selectedApplicant
    ? calcEligibility(selectedApplicant.annual_income, appForm.loan_type)
    : 0

  const emiValue = calcEMI(
    Number(appForm.amount_requested),
    RATE_MAP[appForm.loan_type],
    Number(appForm.tenure_months)
  )
  const monthlyIncome = selectedApplicant?.annual_income ? selectedApplicant.annual_income / 12 : 0
  const repaymentRatio = selectedApplicant ? (REPAYMENT_CAPACITY_RATIO[selectedApplicant.employment_status] || 0.40) : 0
  const maxAffordableEmi = monthlyIncome * repaymentRatio
  const existingLoanValue = existingLoans.reduce((sum, loan) => sum + Number(loan.amount_requested || 0), 0)
  const effectiveCreditScore = selectedApplicant
    ? generateCreditScorePreview(selectedApplicant.annual_income, selectedApplicant.employment_status)
    : 0
  const creditScoreRisk = effectiveCreditScore < 600
  const minimumIncomeRisk = Number(selectedApplicant?.annual_income || 0) < MINIMUM_ANNUAL_INCOME
  const totalExposureLimit = eligibleLimit
  const totalExposureExceeded = totalExposureLimit > 0 && Number(appForm.amount_requested || 0) + existingLoanValue > totalExposureLimit
  const duplicateLoanType = isUser && existingLoans.some(loan => loan.loan_type === appForm.loan_type)
  const repaymentCapacityIsInsufficient = emiValue > 0 && maxAffordableEmi > 0 && emiValue > maxAffordableEmi
  const personalLoanExceedsRepaymentLimit = appForm.loan_type === 'personal'
    && maxAffordableEmi > 0
    && calcEMI(Number(appForm.amount_requested), RATE_MAP.personal, 60) > maxAffordableEmi
  const recommendedTenure = findMinimumAffordableTenure(
    Number(appForm.amount_requested),
    RATE_MAP[appForm.loan_type],
    maxAffordableEmi,
  )
  const tenureIsBelowMinimum = appForm.tenure_months !== '' && Number(appForm.tenure_months) < 6

  const phoneIsValid = /^[6-9]\d{9}$/.test(applicantForm.phone)
  const generatedCreditScore = generateCreditScorePreview(applicantForm.annual_income, applicantForm.employment_status)
  const applicantDetailsAreValid = phoneIsValid

  const validateApp = () => {
    const errs = {}
    const amt = Number(appForm.amount_requested)
    const tenure = Number(appForm.tenure_months)
    if (!amt || amt < 10000) errs.amount_requested = 'Amount must be at least ₹10,000'
    else if (amt > 10000000) errs.amount_requested = 'Amount cannot exceed ₹1,00,00,000'
    else if (eligibleLimit > 0 && amt > eligibleLimit)
      errs.amount_requested = `Amount exceeds your eligibility limit of ${fmt(eligibleLimit)} based on your annual income`
    if (totalExposureExceeded) errs.amount_requested = `Amount plus existing loans exceeds your income-based exposure limit of ${fmt(totalExposureLimit)}`
    if (duplicateLoanType) errs.amount_requested = 'You have already applied for this loan type.'
    if (minimumIncomeRisk) errs.amount_requested = 'A minimum annual income of ₹3,00,000 is required for Personal and Home Loans'
    if (creditScoreRisk) errs.amount_requested = 'A credit score below 600 is not eligible for a new loan application'
    if (appForm.loan_type === 'personal' && tenure > 60) errs.tenure_months = 'Personal Loan tenure cannot exceed 60 months'
    else if (!tenure || tenure < 6 || tenure > 360) errs.tenure_months = 'Tenure must be between 6 and 360 months'
    return errs
  }

  const handleCreateApplicant = async (e) => {
    e.preventDefault()
    if (!applicantDetailsAreValid) return
    setLoading(true)
    setApiError('')
    try {
      const payload = { ...applicantForm, annual_income: Number(applicantForm.annual_income) }
      if (!isUser && generatedCreditScore) payload.credit_score = generatedCreditScore
      else delete payload.credit_score
      const res = await createApplicant(payload)
      setSelectedApplicant(res.data)
      setStep('application')
    } catch (err) {
      if (isUser && err.response?.status === 409) {
        try {
          const applicantsResponse = await listApplicants()
          const existingApplicant = applicantsResponse.data.find(
            applicant => applicant.email.toLowerCase() === applicantForm.email.toLowerCase(),
          )
          if (existingApplicant) {
            setApplicants([existingApplicant])
            setSelectedApplicant(existingApplicant)
            setStep('application')
            setApiError('')
            return
          }
        } catch (_) {
          // Preserve the original duplicate-profile message when recovery is unavailable.
        }
      }
      setApiError(err.response?.data?.detail || 'Failed to create applicant')
    } finally {
      setLoading(false)
    }
  }

  const handleSubmitApp = async (e) => {
    e.preventDefault()
    const errs = validateApp()
    if (Object.keys(errs).length > 0) { setErrors(errs); return }
    setErrors({})
    setLoading(true)
    setApiError('')
    try {
      const res = await createApplication({
        applicant_id: selectedApplicant.id,
        loan_type: appForm.loan_type,
        amount_requested: Number(appForm.amount_requested),
        tenure_months: Number(appForm.tenure_months),
        purpose: 'General loan application',
        acknowledge_repayment_risk: repaymentRiskAcknowledged,
      })
      setCreatedApplication(res.data)
      setStep('documents')
    } catch (err) {
      setApiError(err.response?.data?.detail || 'Failed to submit application')
    } finally {
      setLoading(false)
    }
  }

  const handleDocumentChange = (docType, file) => {
    setDocumentFiles(prev => ({ ...prev, [docType]: file || null }))
  }

  const getIdentityValidationError = () => {
    if (!panNumber.trim() || !aadhaarNumber.trim()) return 'PAN Number and Aadhaar Number are required'
    if (!PAN_PATTERN.test(panNumber.trim())) return 'PAN must follow ABCDE1234F format (5 letters, 4 digits, 1 letter)'
    if (!/^\d{12}$/.test(aadhaarNumber.trim())) return 'Aadhaar Number must contain exactly 12 digits'
    return ''
  }

  const handleSkipDocuments = () => {
    const identityError = getIdentityValidationError()
    if (identityError) { setApiError(identityError); return }
    if (createdApplication?.id) navigate(`/applications/${createdApplication.id}`)
  }

  const handleUploadDocuments = async () => {
    if (!createdApplication?.id) return
    const identityError = getIdentityValidationError()
    if (identityError) { setApiError(identityError); return }
    setLoading(true)
    setApiError('')
    try {
      const selectedDocs = Object.entries(documentFiles).filter(([, file]) => Boolean(file))
      for (const [docType, file] of selectedDocs) {
        const formData = new FormData()
        formData.append('doc_type', docType)
        formData.append('file', file)
        await uploadDocument(createdApplication.id, formData)
      }
      navigate(`/applications/${createdApplication.id}`)
    } catch (err) {
      setApiError(err.response?.data?.detail || 'Failed to upload documents')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container" style={{ maxWidth: 600 }}>
      <h1 className="page-title">New Loan Application</h1>

      {step === 'select' && (
        <div className="card">
          <h3 style={{ marginBottom: '1rem' }}>Step 1: Select or Create Applicant</h3>
          {applicants.length > 0 && (
            <div className="form-group">
              <label htmlFor="existing-applicant">Select existing applicant</label>
              <select onChange={e => {
                const a = applicants.find(x => x.id === Number(e.target.value))
                if (a) { setSelectedApplicant(a); setStep('application') }
              }} id="existing-applicant">
                <option value="">-- Select --</option>
                {applicants.map(a => <option key={a.id} value={a.id}>{a.name} ({a.email})</option>)}
              </select>
            </div>
          )}
          <p style={{ textAlign: 'center', color: '#888', margin: '0.5rem 0' }}>— or —</p>
          <button className="btn btn-primary" style={{ width: '100%' }} onClick={() => setStep('new_applicant')}>
            Create New Applicant Profile
          </button>
        </div>
      )}

      {step === 'new_applicant' && (
        <div className="card">
          <h3 style={{ marginBottom: '1rem' }}>Step 1: Applicant Details</h3>
          {apiError && <div className="error-banner">{apiError}</div>}
          <form onSubmit={handleCreateApplicant}>
            <div className="form-group"><label htmlFor="applicant-name">Full Name</label>
              <input id="applicant-name" value={applicantForm.name} readOnly={isUser} onChange={e => setApplicantForm({ ...applicantForm, name: e.target.value })} required /></div>
            <div className="form-group"><label htmlFor="applicant-email">Email</label>
              <input id="applicant-email" type="email" value={applicantForm.email} readOnly={isUser} onChange={e => setApplicantForm({ ...applicantForm, email: e.target.value })} required /></div>
            <div className="form-group"><label htmlFor="applicant-phone">Phone</label>
              <input id="applicant-phone" inputMode="numeric" maxLength="10" value={applicantForm.phone}
                onChange={e => setApplicantForm({ ...applicantForm, phone: e.target.value.replace(/\D/g, '').slice(0, 10) })}
                placeholder="10-digit mobile number" required />
              {applicantForm.phone && !phoneIsValid && <span className="field-error">Enter a valid 10-digit mobile number starting with 6, 7, 8, or 9</span>}</div>
            <div className="form-group"><label htmlFor="annual-income">Annual Income (₹)</label>
              <input id="annual-income" type="number" min={MINIMUM_ANNUAL_INCOME} value={applicantForm.annual_income} onChange={e => setApplicantForm({ ...applicantForm, annual_income: e.target.value })} required /></div>
            {Number(applicantForm.annual_income || 0) < MINIMUM_ANNUAL_INCOME && (
              <span className="field-error">Minimum annual income for Personal and Home Loans is ₹3,00,000.</span>
            )}
            {!isUser && (
              <div className="form-group">
                <label htmlFor="generated-credit-score">Credit Score (Auto-generated)</label>
                <input id="generated-credit-score" value={generatedCreditScore || 'Enter income to generate'} readOnly />
                <span style={{ display: 'block', color: '#65738a', fontSize: '0.78rem', marginTop: 4 }}>
                  Generated from annual income and employment status.
                </span>
              </div>
            )}
            <div className="form-group"><label htmlFor="employment-status">Employment Status</label>
              <select id="employment-status" value={applicantForm.employment_status} onChange={e => setApplicantForm({ ...applicantForm, employment_status: e.target.value })}>
                <option value="salaried">Salaried</option>
                <option value="self_employed">Self Employed</option>
                <option value="unemployed">Unemployed</option>
              </select></div>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <button type="submit" className="btn btn-primary" disabled={loading || !applicantDetailsAreValid}>{loading ? <span className="spinner" /> : 'Next →'}</button>
              <button type="button" className="btn" style={{ background: '#eee' }} onClick={() => setStep('select')}>Back</button>
            </div>
          </form>
        </div>
      )}

      {step === 'application' && selectedApplicant && (
        <div className="card">
          <h3 style={{ marginBottom: '1rem' }}>Step 2: Loan Application Details</h3>

          {/* Applicant + eligibility banner */}
          <div style={{ background: '#e8f5e9', border: '1px solid #a5d6a7', borderRadius: 8, padding: '0.75rem 1rem', marginBottom: '1rem', fontSize: '0.88rem' }}>
            <div style={{ fontWeight: 700, marginBottom: 4 }}>Applicant: {selectedApplicant.name}</div>
            <div style={{ display: 'flex', gap: '1.5rem', flexWrap: 'wrap', color: '#2e7d32' }}>
              <span>Annual Income: <strong>{fmt(selectedApplicant.annual_income)}</strong></span>
              {eligibleLimit > 0 && (
                <span>Eligible Loan Limit: <strong>{fmt(eligibleLimit)}</strong></span>
              )}
              {(!isUser && effectiveCreditScore > 0) && (
                <span>Credit Score: <strong>{effectiveCreditScore}</strong></span>
              )}
              {isUser && <span>Existing Loans: <strong>{existingLoans.length}</strong> ({fmt(existingLoanValue)})</span>}
            </div>
          </div>

          {apiError && <div className="error-banner">{apiError}</div>}

          <form onSubmit={handleSubmitApp}>
            <div className="form-group">
              <label htmlFor="loan-type">Loan Type</label>
              <select id="loan-type" value={appForm.loan_type}
                onChange={e => { setAppForm({ ...appForm, loan_type: e.target.value, amount_requested: '' }); setRepaymentRiskAcknowledged(false); setErrors({}) }}>
                <option value="personal">Personal Loan</option>
                <option value="home">Home Loan</option>
              </select>
              {duplicateLoanType && <span className="field-error">You have already applied for this loan type.</span>}
            </div>

            <div className="form-group">
              <label htmlFor="amount-requested">Amount Requested (₹)</label>
              <input type="number" id="amount-requested" value={appForm.amount_requested}
                onChange={e => { setAppForm({ ...appForm, amount_requested: e.target.value }); setRepaymentRiskAcknowledged(false); setErrors(prev => ({ ...prev, amount_requested: '' })) }}
                placeholder={eligibleLimit > 0 ? `Max eligible: ${fmt(eligibleLimit)}` : 'Enter amount'} required />
              {/* Live eligibility bar */}
              {eligibleLimit > 0 && Number(appForm.amount_requested) > 0 && (
                <div style={{ marginTop: 6 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', color: '#555', marginBottom: 3 }}>
                    <span>₹0</span>
                    <span style={{ color: Number(appForm.amount_requested) > eligibleLimit ? '#c62828' : '#2e7d32', fontWeight: 600 }}>
                      {Number(appForm.amount_requested) > eligibleLimit ? '⚠ Over limit' : `${Math.round((Number(appForm.amount_requested) / eligibleLimit) * 100)}% of limit`}
                    </span>
                    <span>{fmt(eligibleLimit)}</span>
                  </div>
                  <div style={{ background: '#e0e0e0', borderRadius: 999, height: 8, overflow: 'hidden' }}>
                    <div style={{
                      height: '100%', borderRadius: 999,
                      width: `${Math.min((Number(appForm.amount_requested) / eligibleLimit) * 100, 100)}%`,
                      background: Number(appForm.amount_requested) > eligibleLimit ? '#c62828' : 'linear-gradient(90deg,#1a237e,#2a9d8f)',
                      transition: 'width 0.25s ease',
                    }} />
                  </div>
                </div>
              )}
              {errors.amount_requested && <span className="field-error">{errors.amount_requested}</span>}
              {appForm.amount_requested !== '' && Number(appForm.amount_requested) < 10000 && (
                <span className="field-error">Minimum loan amount is ₹10,000.</span>
              )}
              {isUser && creditScoreRisk && <span className="field-error">Credit score must be at least 600 for a new loan.</span>}
              {minimumIncomeRisk && <span className="field-error">Minimum annual income for Personal and Home Loans is ₹3,00,000.</span>}
            </div>

            <div className="form-group">
              <label htmlFor="tenure-months">Tenure (months)</label>
              <input type="number" id="tenure-months" value={appForm.tenure_months}
                onChange={e => { setAppForm({ ...appForm, tenure_months: e.target.value }); setRepaymentRiskAcknowledged(false); setErrors(prev => ({ ...prev, tenure_months: '' })) }}
                min="6" max={appForm.loan_type === 'personal' ? 60 : 360}
                placeholder={appForm.loan_type === 'personal' ? '6 to 60 months' : 'Minimum 6 months'} required />
              {tenureIsBelowMinimum && <span className="field-error">Minimum tenure is 6 months.</span>}
              {personalLoanExceedsRepaymentLimit && <span className="field-error">You are not eligible for this Personal Loan because it cannot be repaid within the maximum 60-month tenure.</span>}
              {!tenureIsBelowMinimum && errors.tenure_months && <span className="field-error">{errors.tenure_months}</span>}
            </div>

            {/* Live EMI calculator */}
            {Number(appForm.amount_requested) > 0 && Number(appForm.tenure_months) >= 6 && (
              <div style={{ background: '#f0f4ff', border: '1px solid #c3d3f5', borderRadius: 8, padding: '0.85rem 1rem', marginBottom: '1rem' }}>
                <div style={{ fontWeight: 700, color: '#1a237e', marginBottom: 8, fontSize: '0.9rem' }}>📊 EMI Calculator (Indicative)</div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 10 }}>
                  <div style={{ background: '#fff', borderRadius: 6, padding: '0.6rem 0.8rem', textAlign: 'center', border: '1px solid #dde5ff' }}>
                    <div style={{ fontSize: '0.7rem', color: '#666', textTransform: 'uppercase', letterSpacing: '0.06em' }}>Monthly EMI</div>
                    <div style={{ fontWeight: 800, fontSize: '1.15rem', color: '#1a237e', marginTop: 2 }}>{fmt(emiValue)}</div>
                  </div>
                  <div style={{ background: '#fff', borderRadius: 6, padding: '0.6rem 0.8rem', textAlign: 'center', border: '1px solid #dde5ff' }}>
                    <div style={{ fontSize: '0.7rem', color: '#666', textTransform: 'uppercase', letterSpacing: '0.06em' }}>Interest Rate</div>
                    <div style={{ fontWeight: 800, fontSize: '1.15rem', color: '#1a237e', marginTop: 2 }}>{RATE_MAP[appForm.loan_type]}% p.a.</div>
                  </div>
                  <div style={{ background: '#fff', borderRadius: 6, padding: '0.6rem 0.8rem', textAlign: 'center', border: '1px solid #dde5ff' }}>
                    <div style={{ fontSize: '0.7rem', color: '#666', textTransform: 'uppercase', letterSpacing: '0.06em' }}>Total Payable</div>
                    <div style={{ fontWeight: 800, fontSize: '1.15rem', color: '#1a237e', marginTop: 2 }}>{fmt(emiValue * Number(appForm.tenure_months))}</div>
                  </div>
                  <div style={{ background: '#fff', borderRadius: 6, padding: '0.6rem 0.8rem', textAlign: 'center', border: '1px solid #dde5ff' }}>
                    <div style={{ fontSize: '0.7rem', color: '#666', textTransform: 'uppercase', letterSpacing: '0.06em' }}>Max Affordable EMI</div>
                    <div style={{ fontWeight: 800, fontSize: '1.15rem', color: repaymentCapacityIsInsufficient ? '#c62828' : '#2e7d32', marginTop: 2 }}>{fmt(maxAffordableEmi)}</div>
                  </div>
                </div>
                {repaymentCapacityIsInsufficient && (
                  <div style={{ marginTop: 8, background: '#fff8e1', border: '1px solid #ffd54f', color: '#795548', borderRadius: 6, padding: '0.65rem 0.75rem', fontSize: '0.8rem', lineHeight: 1.5 }}>
                    Selected EMI ({fmt(emiValue)}) exceeds the recommended affordable EMI ({fmt(maxAffordableEmi)}). The minimum recommended tenure for this loan amount is {recommendedTenure ? `${recommendedTenure} months` : 'more than 360 months'}. You may continue with the selected tenure, but the application will carry a higher risk score and may be rejected during underwriting.
                    <label style={{ display: 'flex', gap: 8, alignItems: 'flex-start', marginTop: 8, cursor: 'pointer', fontWeight: 600 }}>
                      <input type="checkbox" checked={repaymentRiskAcknowledged} onChange={e => setRepaymentRiskAcknowledged(e.target.checked)} style={{ width: 'auto', marginTop: 3 }} />
                      I understand and want to continue with this repayment risk.
                    </label>
                  </div>
                )}
                <div style={{ fontSize: '0.72rem', color: '#888', marginTop: 6 }}>* Indicative only. Actual rate subject to bank review.</div>
              </div>
            )}

            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <button type="submit" className="btn btn-primary" disabled={loading || personalLoanExceedsRepaymentLimit || (repaymentCapacityIsInsufficient && !repaymentRiskAcknowledged)}>
                {loading ? <span className="spinner" /> : 'Next: Document Upload'}
              </button>
              <button type="button" className="btn" style={{ background: '#eee' }} onClick={() => setStep('select')}>Back</button>
            </div>
          </form>
        </div>
      )}

      {step === 'documents' && createdApplication && (
        <div className="card">
          <h3 style={{ marginBottom: '0.5rem' }}>Step 3: Document Upload (Optional)</h3>
          <p style={{ color: '#666', marginBottom: '1rem', fontSize: '0.9rem' }}>
            Upload document names for demo tracking, or skip this step and submit the application without documents.
          </p>

          <div style={{ background: '#e8f5e9', border: '1px solid #a5d6a7', borderRadius: 8, padding: '0.75rem 1rem', marginBottom: '1rem', fontSize: '0.88rem' }}>
            Application <strong>#{createdApplication.id}</strong> created for <strong>{selectedApplicant?.name}</strong>.
          </div>

          {apiError && <div className="error-banner">{apiError}</div>}

          {/* PAN and Aadhaar Number Manual Entry */}
          <div style={{ background: '#f5f5f5', border: '1px solid #ddd', borderRadius: 8, padding: '1rem', marginBottom: '1rem' }}>
            <h4 style={{ marginBottom: '0.75rem', color: '#1a237e', fontSize: '0.95rem', fontWeight: 600 }}>Identity Details</h4>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
              <div className="form-group" style={{ marginBottom: 0 }}>
                <label htmlFor="pan-number">PAN Number <span style={{ color: '#d32f2f' }}>*</span></label>
                <input
                  id="pan-number"
                  type="text"
                  placeholder="ABCDE1234F"
                  value={panNumber}
                  onChange={e => setPanNumber(e.target.value.toUpperCase().slice(0, 10))}
                  maxLength="10"
                  pattern="[A-Z]{5}[0-9]{4}[A-Z]"
                  style={{ textTransform: 'uppercase', borderColor: !panNumber || PAN_PATTERN.test(panNumber) ? '#ddd' : '#d32f2f' }}
                />
                {panNumber && !PAN_PATTERN.test(panNumber) && (
                  <span className="field-error">Use 5 letters + 4 digits + 1 letter, for example ABCDE1234F.</span>
                )}
                {panNumber && PAN_PATTERN.test(panNumber) && <span style={{ display: 'block', marginTop: 4, fontSize: '0.75rem', color: '#4caf50' }}>Valid PAN ✓</span>}
              </div>
              <div className="form-group" style={{ marginBottom: 0 }}>
                <label htmlFor="aadhaar-number">Aadhaar Number <span style={{ color: '#d32f2f' }}>*</span></label>
                <input
                  id="aadhaar-number"
                  type="text"
                  placeholder="123456789012"
                  value={aadhaarNumber}
                  onChange={e => setAadhaarNumber(e.target.value.replace(/\D/g, '').slice(0, 12))}
                  maxLength="12"
                  inputMode="numeric"
                  pattern="[0-9]{12}"
                  style={{ borderColor: !aadhaarNumber || /^\d{12}$/.test(aadhaarNumber) ? '#ddd' : '#d32f2f' }}
                />
                {aadhaarNumber && !/^\d{12}$/.test(aadhaarNumber) && (
                  <span className="field-error">Aadhaar must contain exactly 12 digits.</span>
                )}
                {aadhaarNumber && /^\d{12}$/.test(aadhaarNumber) && <span style={{ display: 'block', marginTop: 4, fontSize: '0.75rem', color: '#4caf50' }}>Valid Aadhaar ✓</span>}
              </div>
            </div>
          </div>

          {/* Document File Uploads */}
          <div style={{ display: 'grid', gap: '0.85rem', marginBottom: '1rem' }}>
            <h4 style={{ marginBottom: '0.5rem', color: '#1a237e', fontSize: '0.95rem', fontWeight: 600 }}>Upload Documents (Optional)</h4>
            {REQUIRED_DEMO_DOCS.map(doc => (
              <div key={doc.key} className="form-group" style={{ marginBottom: 0 }}>
                <label htmlFor={`doc-${doc.key}`}>{doc.label}</label>
                <input
                  id={`doc-${doc.key}`}
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={e => handleDocumentChange(doc.key, e.target.files?.[0])}
                />
                {documentFiles[doc.key] && (
                  <span style={{ display: 'block', marginTop: 4, color: '#2e7d32', fontSize: '0.8rem' }}>
                    Selected: {documentFiles[doc.key].name}
                  </span>
                )}
              </div>
            ))}
          </div>

          <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
            <button type="button" className="btn btn-primary" onClick={handleUploadDocuments} disabled={loading || !PAN_PATTERN.test(panNumber) || !/^\d{12}$/.test(aadhaarNumber)}>
              {loading ? <span className="spinner" /> : 'Upload & Finish'}
            </button>
            <button type="button" className="btn" style={{ background: '#eee' }} onClick={handleSkipDocuments} disabled={loading || !PAN_PATTERN.test(panNumber) || !/^\d{12}$/.test(aadhaarNumber)}>
              Skip & Finish
            </button>
            <button type="button" className="btn" style={{ background: '#eee' }} onClick={() => setStep('application')} disabled={loading}>
              Back
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
