import { useEffect, useState } from 'react'
import { X, CheckCircle, AlertCircle } from 'lucide-react'
import { getStatus } from '../api'

const POLL_MS = 2000

const STEPS = [
  { label: 'Fetching Play Store reviews', pct: 5 },
  { label: 'Ingestion & PII filtering', pct: 25 },
  { label: 'Theme analysis (Groq AI)', pct: 35 },
  { label: 'Assigning reviews to themes', pct: 55 },
  { label: 'Note & action generation', pct: 70 },
  { label: 'Email draft', pct: 82 },
  { label: 'Complete', pct: 100 },
]

export default function ProgressView({ runId, onComplete, onCancel }) {
  const [statusData, setStatusData] = useState(null)

  useEffect(() => {
    if (!runId) return
    const poll = async () => {
      try {
        const d = await getStatus(runId)
        setStatusData(d)
        if (d.status === 'done' || d.status === 'error') onComplete(d)
      } catch {}
    }
    poll()
    const iv = setInterval(poll, POLL_MS)
    return () => clearInterval(iv)
  }, [runId, onComplete])

  const pct = statusData?.progress_pct ?? 0
  const isError = statusData?.status === 'error'
  const currentStep = STEPS.findLastIndex((s) => pct >= s.pct)

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F5F5F5] p-8">
      <div className="bg-white rounded-2xl border border-gray-100 p-10 w-full max-w-md">
        {/* Header */}
        <div className="flex items-start justify-between mb-8">
          <div>
            <p className="text-[10px] font-black text-gray-300 uppercase tracking-widest mb-2">Analysis in progress</p>
            <h2 className="text-2xl font-black text-[#0D0D0D] leading-tight">
              {isError ? 'Something went wrong' : 'Running…'}
            </h2>
          </div>
          <button onClick={onCancel} className="p-1.5 text-gray-300 hover:text-gray-500 rounded-lg transition-colors">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Big percentage */}
        <div className="mb-6">
          <p className={`text-7xl font-black leading-none mb-4 ${isError ? 'text-red-400' : 'text-[#0D0D0D]'}`}>
            {isError ? '!' : `${pct}%`}
          </p>
          <div className="w-full bg-gray-100 rounded-full h-1.5">
            <div
              className={`h-1.5 rounded-full transition-all duration-700 ${isError ? 'bg-red-400' : 'bg-[#00C805]'}`}
              style={{ width: `${isError ? 100 : pct}%` }}
            />
          </div>
        </div>

        {/* Steps */}
        <div className="space-y-3">
          {STEPS.map((step, i) => {
            const done = pct > step.pct
            const current = i === currentStep && !done && pct > 0
            return (
              <div key={step.label} className="flex items-center gap-3">
                {done ? (
                  <CheckCircle className="w-4 h-4 text-[#00C805] shrink-0" />
                ) : isError && current ? (
                  <AlertCircle className="w-4 h-4 text-red-400 shrink-0" />
                ) : current ? (
                  <div className="w-4 h-4 border-2 border-[#00C805] border-t-transparent rounded-full animate-spin shrink-0" />
                ) : (
                  <div className="w-4 h-4 rounded-full border-2 border-gray-200 shrink-0" />
                )}
                <span className={`text-sm font-semibold ${
                  done ? 'text-[#00C805]' : current ? 'text-[#0D0D0D]' : 'text-gray-300'
                }`}>
                  {step.label}
                </span>
              </div>
            )
          })}
        </div>

        {isError && (
          <div className="mt-6 p-4 bg-red-50 border border-red-100 rounded-xl">
            <p className="text-sm text-red-600 font-medium mb-3">{statusData?.error || 'An unexpected error occurred.'}</p>
            <button onClick={onCancel} className="btn-outline text-sm">Back to Dashboard</button>
          </div>
        )}
      </div>
    </div>
  )
}
