import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export const fetchLots = (params = {}) => api.get('/lots', { params }).then((r) => r.data)
export const fetchLot = (id) => api.get(`/lots/${id}`).then((r) => r.data)
export const fetchTasks = (params = {}) => api.get('/tasks', { params }).then((r) => r.data)
export const createDaily = (stageId, payload) => api.post(`/stages/${stageId}/daily/`, payload).then((r) => r.data)
export const postComment = (payload) => api.post('/comments/', payload).then((r) => r.data)
export const patchStage = (id, payload) => api.patch(`/stages/${id}/`, payload).then((r) => r.data)
export const createTask = (payload) => api.post('/tasks/', payload).then((r) => r.data)
export const fetchLotTimeline = (id) => api.get(`/lots/${id}/timeline/`).then((r) => r.data)
export const fetchLotStages = (id) => api.get(`/lots/${id}/stages/`).then((r) => r.data)
export const fetchLotEvents = (id) => api.get(`/lots/${id}/events/`).then((r) => r.data)

export default api
