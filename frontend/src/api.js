import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export const uploadProject = (file, targetVersion, onProgress) => {
  const form = new FormData()
  form.append('file', file)
  form.append('target_java_version', targetVersion)
  return api.post('/migrate/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: e => onProgress && onProgress(Math.round((e.loaded * 100) / e.total)),
  })
}

export const uploadSingleFile = (file, targetVersion) => {
  const form = new FormData()
  form.append('file', file)
  form.append('target_java_version', targetVersion)
  return api.post('/migrate/file', form, { headers: { 'Content-Type': 'multipart/form-data' } })
}

export const migrateGit = (gitUrl, targetVersion) =>
  api.post('/migrate/git', { git_url: gitUrl, target_java_version: targetVersion })

export const getStatus = jobId => api.get(`/migrate/${jobId}/status`)
export const getReport = jobId => api.get(`/migrate/${jobId}/report`)
export const getChangelog = jobId => api.get(`/migrate/${jobId}/changelog`)
export const submitReview = (jobId, decision) => api.post(`/migrate/${jobId}/review`, { decision })
export const getDownloadUrl = jobId => `/api/migrate/${jobId}/download`
export const getFileDownloadUrl = jobId => `/api/migrate/${jobId}/download-file`
export const getReportDownloadUrl = (jobId, format) => `/api/migrate/${jobId}/report/download?format=${format}`
export const getDemoExamples = () => api.get('/demo/examples')
