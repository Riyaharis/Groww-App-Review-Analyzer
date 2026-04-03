import { useState, useEffect } from 'react'
import { Play, RefreshCw, ArrowRight } from 'lucide-react'
import { scrapeAndRun, getHistory, getSchedulerStatus } from '../api'

export default function Dashboard({ onRunStarted, onSelectRun }) {
  const [loading, setLoading] = useState(false)
  const [history, setHistory] = useState([])
  const [scheduler, setScheduler] = useState(null)
  const [weeks, setWeeks] = useState(10)
  const [count, setCount] = useState(500)
  const [error, setError] = useState(null)

  useEffect(() => {
    getHistory().then(setHistory).catch(() => {})
    getSchedulerStatus().then(setScheduler).catch(() => {})
  }, [])

  async function handleRun() {
    setLoading(true)
    setError(null)
    try {
      const { run_id } = await scrapeAndRun(weeks, count)
      onRunStarted(run_id)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const totalReviews = history.reduce((s, h) => s + (h.review_count || 0), 0)
  const lastRun = history[0]

  return (
    <div className="min-h-screen">
      {/* ── Dark hero ── */}
      <div className="bg-[#0D0D0D] px-10 pt-12 pb-10">
        <p className="text-white/40 text-xs font-bold uppercase tracking-[0.2em] mb-4">Groww Reviews Analyzer</p>
        <h1 className="text-white font-black text-5xl leading-none tracking-tight mb-2">
          Weekly Pulse
        </h1>
        <p className="text-white/40 text-sm font-medium mb-10">
          AI-powered Play Store review analysis · {new Date().toLocaleDateString('en-IN', { dateStyle: 'long' })}
        </p>

        {/* Big stats */}
        <div className="grid grid-cols-3 gap-4">
          <div className="bg-white/[0.04] border border-white/[0.06] rounded-2xl px-6 py-5">
            <p className="text-[#00C805] font-black text-6xl leading-none">{history.length}</p>
            <p className="text-white/40 text-xs font-bold uppercase tracking-widest mt-3">Total Runs</p>
          </div>
          <div className="bg-white/[0.04] border border-white/[0.06] rounded-2xl px-6 py-5">
            <p className="text-white font-black text-6xl leading-none">
              {totalReviews > 999 ? `${(totalReviews / 1000).toFixed(1)}k` : totalReviews}
            </p>
            <p className="text-white/40 text-xs font-bold uppercase tracking-widest mt-3">Reviews Analyzed</p>
          </div>
          <div className="bg-white/[0.04] border border-white/[0.06] rounded-2xl px-6 py-5">
            <p className={`font-black text-3xl leading-none mt-2 ${lastRun ? 'text-white' : 'text-white/20'}`}>
              {lastRun ? lastRun.week_ending : 'No runs yet'}
            </p>
            <p className="text-white/40 text-xs font-bold uppercase tracking-widest mt-3">Last Run</p>
          </div>
        </div>
      </div>

      {/* ── Trigger section ── */}
      <div className="px-10 py-8">
        <div className="bg-white rounded-2xl border border-gray-100 p-8 mb-6">
          <div className="flex items-start justify-between">
            <div className="flex-1 max-w-xl">
              <h2 className="text-2xl font-black text-[#0D0D0D] tracking-tight mb-1">
                Fetch &amp; Analyze
              </h2>
              <p className="text-gray-500 text-sm mb-6">
                Pulls up to <strong className="text-[#0D0D0D]">5,000 latest English reviews</strong> from the Groww Android app
                on Google Play Store, identifies themes with Groq AI, and drafts your weekly email summary.
              </p>

              <div className="flex items-center gap-4">
                {/* Week selector */}
                <div>
                  <label className="block text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1.5">
                    Review Window
                  </label>
                  <select
                    value={weeks}
                    onChange={(e) => setWeeks(Number(e.target.value))}
                    className="px-4 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-sm font-bold text-[#0D0D0D] focus:outline-none focus:ring-2 focus:ring-[#00C805]"
                  >
                    {[8, 9, 10, 11, 12].map((w) => (
                      <option key={w} value={w}>{w} weeks</option>
                    ))}
                  </select>
                </div>

                {/* Review count selector */}
                <div>
                  <label className="block text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1.5">
                    Max Reviews
                  </label>
                  <select
                    value={count}
                    onChange={(e) => setCount(Number(e.target.value))}
                    className="px-4 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-sm font-bold text-[#0D0D0D] focus:outline-none focus:ring-2 focus:ring-[#00C805]"
                  >
                    {[500, 1000, 2000, 5000].map((c) => (
                      <option key={c} value={c}>{c.toLocaleString()}</option>
                    ))}
                  </select>
                </div>

                <div className="pt-5">
                  <button
                    onClick={handleRun}
                    disabled={loading}
                    className="btn-green text-base"
                  >
                    {loading ? (
                      <><RefreshCw className="w-4 h-4 animate-spin" /> Starting…</>
                    ) : (
                      <><Play className="w-4 h-4" /> Run Analysis</>
                    )}
                  </button>
                </div>
              </div>

              {error && (
                <div className="mt-4 px-4 py-3 bg-red-50 border border-red-100 rounded-xl text-sm text-red-600 font-medium">
                  {error}
                </div>
              )}
            </div>

            {/* Scheduler badge */}
            {scheduler && (
              <div className={`ml-8 shrink-0 rounded-2xl border px-5 py-4 text-center min-w-[120px] ${
                scheduler.enabled
                  ? 'bg-[#00C805]/5 border-[#00C805]/20'
                  : 'bg-gray-50 border-gray-100'
              }`}>
                <div className={`w-2 h-2 rounded-full mx-auto mb-2 ${scheduler.enabled ? 'bg-[#00C805]' : 'bg-gray-300'}`} />
                <p className="text-[10px] font-black uppercase tracking-widest text-gray-400 mb-1">Weekly Schedule</p>
                <p className={`font-black text-sm ${scheduler.enabled ? 'text-[#007803]' : 'text-gray-400'}`}>
                  {scheduler.enabled ? 'Active' : 'Inactive'}
                </p>
                {scheduler.enabled && scheduler.next_run && (
                  <p className="text-[10px] text-gray-400 mt-1">
                    {new Date(scheduler.next_run).toLocaleDateString('en-IN')}
                  </p>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Recent runs */}
        {history.length > 0 && (
          <div className="bg-white rounded-2xl border border-gray-100 overflow-hidden">
            <div className="px-8 py-5 border-b border-gray-50 flex items-center justify-between">
              <h3 className="font-black text-[#0D0D0D] text-sm uppercase tracking-widest">Recent Runs</h3>
              <span className="text-[10px] font-bold text-gray-300 uppercase tracking-widest">{history.length} total</span>
            </div>
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-50">
                  <th className="px-8 py-3 text-left text-[10px] font-black text-gray-300 uppercase tracking-widest">Week Ending</th>
                  <th className="px-8 py-3 text-left text-[10px] font-black text-gray-300 uppercase tracking-widest">Reviews</th>
                  <th className="px-8 py-3 text-left text-[10px] font-black text-gray-300 uppercase tracking-widest">Themes</th>
                  <th className="px-8 py-3" />
                </tr>
              </thead>
              <tbody>
                {history.slice(0, 5).map((entry, i) => (
                  <tr
                    key={entry.run_id}
                    onClick={() => onSelectRun && onSelectRun(entry.run_id)}
                    className={`cursor-pointer hover:bg-[#00C805]/5 transition-colors ${i < history.length - 1 ? 'border-b border-gray-50' : ''}`}
                  >
                    <td className="px-8 py-4 font-bold text-sm text-[#0D0D0D]">{entry.week_ending}</td>
                    <td className="px-8 py-4 text-sm text-gray-500 font-medium">{entry.review_count.toLocaleString()}</td>
                    <td className="px-8 py-4">
                      <span className="badge-green">{entry.theme_count} themes</span>
                    </td>
                    <td className="px-8 py-4 text-right">
                      <ArrowRight className="w-4 h-4 text-gray-300 inline" />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
