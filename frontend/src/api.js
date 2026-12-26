async function request(path, options = {}) {
  const response = await fetch(`/api${path}`, options)

  const data = await response.json().catch(() => null)

  if (!response.ok) {
    throw new Error(
      typeof data?.detail === 'string'
        ? data.detail
        : `Request failed (${response.status})`
    )
  }

  if (data === null) {
    throw new Error('Invalid response from backend')
  }

  return data
}

export function checkHealth() {
  return request('/health')
}

export function uploadProject(file) {
  const form = new FormData()
  form.append('file', file)

  return request('/project/upload', {
    method: 'POST',
    body: form,
  })
}

export function startWorkflow(projectPath) {
  return request(
    `/workflow/start?project_path=${encodeURIComponent(projectPath)}`,
    { method: 'POST' }
  )
}

export function getReport(reportId) {
  return request(`/workflow/reports/${encodeURIComponent(reportId)}`)
}

export function reportDownloadUrl(reportId) {
  return `/api/workflow/reports/${encodeURIComponent(reportId)}/download`
}
