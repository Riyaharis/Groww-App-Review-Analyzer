import { useState, useEffect } from 'react'
import { Power, Play, RefreshCw, CheckCircle, AlertCircle } from 'lucide-react'
import { getSchedulerStatus, enableScheduler, disableScheduler, runSchedulerNow } from '../api'

const DAYS = [
  { value: 'mon', label: 'Monday' }, { value: 'tue', label: 'Tuesday' },
  { value: 'wed', label: 'Wednesday' }, { value: 'thu', label: 'Thursday' },
  { value: 'fri', label: 'Friday' }, { value: 'sat', label: 'Saturday' },
  { value: 'sun', label: 'Sunday' },
]

export default function ScheduleView({ onRunStarted }) {
  const [status, setStatus] = useState(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [day, setDay] = useState('mon')
  const [hour, setHour] = useState(8)
  const [toast, setToast] = useState(null)

  async function refresh() {
    try {
      const s = await getSchedulerStatus()
      setStatus(s)
      setDay(s.schedule_day || 'mon')
      setHour(s.schedule_hour ?? 8)
    } catch {} finally { setLoading(false) }
  }

  useEffect(() => { refresh() }, [])

  function showToast(type, msg) {
    setToast({ type, msg })
    setTimeout(() => setToast(null), 4000)
  }

  async function handleEnable() {
    setBusy(true)
    try { await enableScheduler(day, hour); await refresh(); showToast('ok', `Enabled — runs every ${DAYS.find(d => d.value === day)?.label} at ${String(hour).padStart(2,'0')}:00`) }
    catch (e) { showToast('err', e.message) } finally { setBusy(false) }
  }

  async function handleDisable() {
    setBusy(true)
    try { await disableScheduler(); await refresh(); showToast('ok', 'Scheduler disabled') }
    catch (e) { showToast('err', e.message) } finally { setBusy(false) }
  }

  async function handleNow() {
    setBusy(true)
    try {
      const data = await runSchedulerNow()
      if (data.run_id && onRunStarted) {
        onRunStarted(data.run_id)
      } else {
        showToast('ok', 'Analysis triggered in the background!')
      }
    }
    catch (e) { showToast('err', e.message) } finally { setBusy(false) }
  }

  const isOn = status?.enabled

  return (
    <div className="min-h-screen">
      {/* Header */}
      <div className="bg-[#0D0D0D] px-10 pt-12 pb-10">
        <p className="text-white/40 text-[10px] font-black uppercase tracking-widest mb-2">Automation</p>
        <h1 className="text-white font-black text-5xl leading-none tracking-tight mb-6">Schedule</h1>

        {/* Status indicator */}
        <div className="flex items-center gap-3">
          <div className={`w-2.5 h-2.5 rounded-full ${isOn ? 'bg-[#00C805]' : 'bg-white/20'}`} />
          <p className={`font-black text-sm ${isOn ? 'text-[#00C805]' : 'text-white/30'}`}>
            {loading ? 'Loading…' : isOn ? 'Active — auto-runs weekly' : 'Inactive — manual only'}
          </p>
        </div>
      </div>

      <div className="px-10 py-8 max-w-2xl space-y-5">
        {/* Toast */}
        {toast && (
          <div className={`flex items-center gap-3 px-5 py-3.5 rounded-2xl border text-sm font-semibold ${
            toast.type === 'ok' ? 'bg-[#00C805]/5 border-[#00C805]/20 text-[#007803]' : 'bg-red-50 border-red-100 text-red-600'
          }`}>
            {toast.type === 'ok' ? <CheckCircle className="w-4 h-4 shrink-0" /> : <AlertCircle className="w-4 h-4 shrink-0" />}
            {toast.msg}
          </div>
        )}

        {/* Schedule config */}
        <div className="bg-white rounded-2xl border border-gray-100 p-8">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="font-black text-[#0D0D0D] text-lg">Weekly Schedule</h2>
              <p className="text-gray-400 text-sm mt-0.5">Automatically fetch &amp; analyze Groww reviews</p>
            </div>
            {isOn && (
              <button onClick={handleDisable} disabled={busy} className="btn-black text-sm">
                <Power className="w-3.5 h-3.5" /> Disable
              </button>
            )}
          </div>

          {isOn && status?.next_run && (
            <div className="mb-6 grid grid-cols-2 gap-4">
              <div className="bg-gray-50 rounded-xl p-4">
                <p className="text-[10px] font-black text-gray-300 uppercase tracking-widest mb-1">Next Run</p>
                <p className="font-black text-[#0D0D0D]">
                  {new Date(status.next_run).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}
                </p>
              </div>
              {status.last_run && (
                <div className="bg-gray-50 rounded-xl p-4">
                  <p className="text-[10px] font-black text-gray-300 uppercase tracking-widest mb-1">Last Run</p>
                  <p className="font-black text-[#0D0D0D]">
                    {new Date(status.last_run).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}
                  </p>
                  {status.last_status && (
                    <span className={`mt-2 badge ${status.last_status === 'done' ? 'badge-green' : 'badge-red'}`}>
                      {status.last_status}
                    </span>
                  )}
                </div>
              )}
            </div>
          )}

          {!isOn && (
            <>
              <div className="grid grid-cols-2 gap-4 mb-6">
                <div>
                  <label className="block text-[10px] font-black text-gray-300 uppercase tracking-widest mb-2">Day</label>
                  <select value={day} onChange={(e) => setDay(e.target.value)}
                    className="w-full px-4 py-2.5 bg-gray-50 border border-gray-100 rounded-xl text-sm font-bold text-[#0D0D0D] focus:outline-none focus:ring-2 focus:ring-[#00C805]">
                    {DAYS.map((d) => <option key={d.value} value={d.value}>{d.label}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-[10px] font-black text-gray-300 uppercase tracking-widest mb-2">Time (IST)</label>
                  <select value={hour} onChange={(e) => setHour(Number(e.target.value))}
                    className="w-full px-4 py-2.5 bg-gray-50 border border-gray-100 rounded-xl text-sm font-bold text-[#0D0D0D] focus:outline-none focus:ring-2 focus:ring-[#00C805]">
                    {Array.from({ length: 24 }, (_, i) => (
                      <option key={i} value={i}>{String(i).padStart(2, '0')}:00</option>
                    ))}
                  </select>
                </div>
              </div>
              <button onClick={handleEnable} disabled={busy} className="btn-green">
                <Power className="w-4 h-4" /> Enable Schedule
              </button>
            </>
          )}
        </div>

        {/* Run now */}
        <div className="bg-white rounded-2xl border border-gray-100 p-8">
          <h3 className="font-black text-[#0D0D0D] text-lg mb-1">Run Now</h3>
          <p className="text-gray-400 text-sm mb-5">Trigger an immediate scrape + analysis without waiting for the schedule</p>
          <button onClick={handleNow} disabled={busy} className="btn-outline">
            {busy ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
            Trigger Now
          </button>
        </div>
      </div>
    </div>
  )
}
