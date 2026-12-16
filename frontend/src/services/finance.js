import { api } from './api'

export const formatINR = (value) => {
  const n = Number(value || 0)
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2,
  }).format(n)
}

export const getDashboardSummary = (token, year, month) =>
  api.get(`/dashboard/summary?year=${year}&month=${month}`, { token })

export const getInsightsOverview = (token, year, month) =>
  api.get(`/insights/overview?year=${year}&month=${month}`, { token })

export const seedDemoData = (token) => api.post('/demo/seed', {}, { token })

// Catalog
export const getCategories = (token) => api.get('/categories', { token })
export const createCategory = (token, payload) => api.post('/categories', payload, { token })
export const getVendors = (token) => api.get('/vendors', { token })
export const createVendor = (token, payload) => api.post('/vendors', payload, { token })
export const updateVendor = (token, id, payload) => api.put(`/vendors/${id}`, payload, { token })
export const deleteVendor = (token, id) => api.delete(`/vendors/${id}`, { token })

// Expenses
export const getExpenses = (token, params = {}) => {
  const q = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') q.set(k, String(v))
  })
  const qs = q.toString()
  return api.get(`/expenses${qs ? `?${qs}` : ''}`, { token })
}
export const createExpense = (token, payload) => api.post('/expenses', payload, { token })
export const deleteExpense = (token, id) => api.delete(`/expenses/${id}`, { token })

// Budgets
export const getBudgets = (token, year, month) =>
  api.get(`/budgets?year=${year}&month=${month}`, { token })
export const upsertBudget = (token, payload) => api.put('/budgets', payload, { token })
export const deleteBudget = (token, id) => api.delete(`/budgets/${id}`, { token })

// Groups & Splits
export const getGroups = (token) => api.get('/groups', { token })
export const getGroupDetail = (token, id) => api.get(`/groups/${id}`, { token })
export const getGroupBalances = (token, id) => api.get(`/groups/${id}/balances`, { token })
export const createGroup = (token, payload) => api.post('/groups', payload, { token })
export const addGroupMember = (token, id, payload) => api.post(`/groups/${id}/members`, payload, { token })
export const addGroupExpense = (token, id, payload) => api.post(`/groups/${id}/expenses`, payload, { token })
export const settleSplit = (token, splitId) => api.post(`/splits/${splitId}/settle`, {}, { token })

// Trips
export const getTrips = (token) => api.get('/trips', { token })
export const createTrip = (token, payload) => api.post('/trips', payload, { token })
export const updateTrip = (token, id, payload) => api.put(`/trips/${id}`, payload, { token })
export const deleteTrip = (token, id) => api.delete(`/trips/${id}`, { token })
