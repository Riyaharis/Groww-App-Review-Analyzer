import { useState, useEffect } from 'react'
import { ChevronRight } from 'lucide-react'
import { getHistory } from '../api'

export default function HistoryView({ onSelectRun }) {
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    getHistory().then(setHistory).catch((e) => setError(e.message)).finally(() => setLoading(false))
  }, [])

  return (
    <div className="min-h-screen">
      {/* Header */}
      <div className="bg-[#0D0D0D] px-10 pt-12 pb-10">
        <p className="text-white/40 text-[10px] font-black uppercase tracking-widest mb-2">All Runs</p>
        <h1 className="text-white font-black text-5xl leading-none tracking-tight">History</h1>
      </div>

      <div className="px-10 py-8">
        {loading && (
          <div className="flex items-center justify-center py-20">
            <div className="w-6 h-6 border-2 border-[#00C805] border-t-transparent rounded-full animate-spin" />
          </div>
        )}

        {error && (
          <div className="bg-red-50 border border-red-100 rounded-2xl p-6 text-sm text-red-600 font-medium">{error}</div>
        )}

        {!loading && !error && history.length === 0 && (
          <div className="bg-white rounded-2xl border border-gray-100 p-20 text-center">
            <p className="text-5xl font-black text-gray-100 mb-4">0</p>
            <p className="text-gray-400 font-bold">No runs yet</p>
            <p className="text-gray-300 text-sm mt-1">Run an analysis from the Dashboard</p>
          </div>
        )}

        {!loading && history.length > 0 && (
          <div className="bg-white rounded-2xl border border-gray-100 overflow-hidden">
            <div className="px-8 py-5 border-b border-gray-50 flex items-center justify-between">
              <h3 className="font-black text-[#0D0D0D] text-sm uppercase tracking-widest">All Runs</h3>
              <span className="text-[10px] font-black text-gray-300 uppercase tracking-widest">{history.length} total</span>
            </div>
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-50">
                  <th className="px-8 py-3 text-left text-[10px] font-black text-gray-300 uppercase tracking-widest">#</th>
                  <th className="px-8 py-3 text-left text-[10px] font-black text-gray-300 uppercase tracking-widest">Week Ending</th>
                  <th className="px-8 py-3 text-left text-[10px] font-black text-gray-300 uppercase tracking-widest">Reviews</th>
                  <th className="px-8 py-3 text-left text-[10px] font-black text-gray-300 uppercase tracking-widest">Themes</th>
                  <th className="px-8 py-3" />
                </tr>
              </thead>
              <tbody>
                {history.map((entry, i) => (
                  <tr
                    key={entry.run_id}
                    onClick={() => onSelectRun(entry.run_id)}
                    className={`cursor-pointer hover:bg-[#00C805]/5 transition-colors ${i < history.length - 1 ? 'border-b border-gray-50' : ''}`}
                  >
                    <td className="px-8 py-4 text-sm font-black text-gray-200">{history.length - i}</td>
                    <td className="px-8 py-4 font-bold text-sm text-[#0D0D0D]">{entry.week_ending}</td>
                    <td className="px-8 py-4 text-sm text-gray-500 font-semibold">{entry.review_count.toLocaleString()}</td>
                    <td className="px-8 py-4">
                      <span className="badge-green">{entry.theme_count} themes</span>
                    </td>
                    <td className="px-8 py-4 text-right">
                      <ChevronRight className="w-4 h-4 text-gray-300 inline" />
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
