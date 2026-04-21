const prefix = '/api/v1'

function formatDetail(detail) {
  if (detail == null) return ''
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map((x) => (x && typeof x === 'object' && x.msg ? x.msg : JSON.stringify(x)))
      .filter(Boolean)
      .join(' ')
  }
  if (typeof detail === 'object') return detail.message || JSON.stringify(detail)
  return String(detail)
}

async function parseJson(res) {
  const text = await res.text()
  let data = null
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    data = { detail: text || 'Invalid response' }
  }
  if (!res.ok) {
    const raw = data && (data.detail ?? data.message)
    const msg = formatDetail(raw) || (typeof data === 'string' ? data : res.statusText)
    throw new Error(msg || 'Request failed')
  }
  return data
}

export async function getHealth() {
  const res = await fetch(`${prefix}/health`)
  return parseJson(res)
}

export async function getStats() {
  const res = await fetch(`${prefix}/stats`)
  return parseJson(res)
}

export async function listScreenings(limit = 50, jobId = null) {
  let url = `${prefix}/screenings?limit=${limit}`
  if (jobId) url += `&job_id=${encodeURIComponent(jobId)}`
  const res = await fetch(url)
  return parseJson(res)
}

export async function analyzeScreening({ file, companyName, roleTitle, jobDescription }) {
  const fd = new FormData()
  fd.append('file', file)
  fd.append('company_name', companyName)
  fd.append('role_title', roleTitle)
  fd.append('job_description', jobDescription)
  const res = await fetch(`${prefix}/screenings/analyze`, {
    method: 'POST',
    body: fd,
  })
  return parseJson(res)
}

export async function listJobs(orgId = null) {
  let url = `${prefix}/jobs`
  if (orgId) url += `?organization_id=${encodeURIComponent(orgId)}`
  const res = await fetch(url)
  return parseJson(res)
}

export async function getJobRecommendations(file) {
  const fd = new FormData()
  fd.append('file', file)
  const res = await fetch(`${prefix}/recommendations`, {
    method: 'POST',
    body: fd,
  })
  return parseJson(res)
}

export async function sendHrChat({ message, history = [] }) {
  const res = await fetch(`${prefix}/chat/hr`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, history }),
  })
  return parseJson(res)
}

