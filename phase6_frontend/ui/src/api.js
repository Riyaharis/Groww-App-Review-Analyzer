/**
 * Centralised API module — all fetch calls go through here.
 */

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

async function _fetch(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, options)
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

export async function scrapeAndRun(weeks = 10, count = 5000, country = 'in') {
  return _fetch('/api/scrape', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ weeks, count, country }),
  })
}

export async function runPipeline(file, weeks) {
  const form = new FormData()
  form.append('file', file)
  form.append('weeks', weeks)
  return _fetch('/api/run', { method: 'POST', body: form })
}

export async function getStatus(runId) {
  return _fetch(`/api/status/${runId}`)
}

export async function sendEmail(runId, recipientOverride = null) {
  return _fetch('/api/send-email', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ run_id: runId, recipient_override: recipientOverride }),
  })
}

export async function getHistory() {
  return _fetch('/api/history')
}

export async function getHistoryEntry(runId) {
  return _fetch(`/api/history/${runId}`)
}

export async function getSchedulerStatus() {
  return _fetch('/api/scheduler/status')
}

export async function enableScheduler(dayOfWeek = 'mon', hour = 8) {
  return _fetch('/api/scheduler/enable', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ day_of_week: dayOfWeek, hour }),
  })
}

export async function disableScheduler() {
  return _fetch('/api/scheduler/disable', { method: 'POST' })
}

export async function runSchedulerNow() {
  return _fetch('/api/scheduler/run-now', { method: 'POST' })
}
