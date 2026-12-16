import axios from 'axios'

export const API_BASE = '/api/v1'

const api = axios.create({ baseURL: API_BASE })

export const buildAuthHeaders = () => {
  const headers = { 'Content-Type': 'application/json' }
  const token = localStorage.getItem('token')

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  return headers
}

// Inject JWT on every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Auth
export const register = (data) => api.post('/auth/register', data)
export const login = (data) => api.post('/auth/login', data)
export const getCurrentUser = () => api.get('/auth/me')

// Applicants
export const createApplicant = (data) => api.post('/applicants/', data)
export const listApplicants = () => api.get('/applicants/')
export const getApplicant = (id) => api.get(`/applicants/${id}`)

// Applications
export const createApplication = (data) => api.post('/applications/', data)
export const listApplications = (params) => api.get('/applications/', { params })
export const getApplication = (id) => api.get(`/applications/${id}`)
export const updateStatus = (id, data) => api.patch(`/applications/${id}/status`, data)
export const uploadDocument = (id, data) => api.post(`/applications/${id}/documents`, data)
export const getDocuments = (id) => api.get(`/applications/${id}/documents`)
export const getDocumentViewUrl = (applicationId, documentId) => `${API_BASE}/applications/${applicationId}/documents/${documentId}/view`
export const replaceDocumentFile = (applicationId, documentId, data) => api.put(`/applications/${applicationId}/documents/${documentId}/file`, data)

// Dashboard
export const getDashboardSummary = () => api.get('/dashboard/summary')

// Phase 5
export const evaluatePhase5 = (applicationId) => api.post(`/phase5/evaluate/${applicationId}`)
export const getPhase5Report = (applicationId) => api.get(`/phase5/report/${applicationId}`)

export default api
