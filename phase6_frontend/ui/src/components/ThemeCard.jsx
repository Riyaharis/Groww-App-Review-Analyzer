import { useState } from 'react'
import { ChevronDown, ChevronUp } from 'lucide-react'

const STARS = { 1: 'text-red-400', 2: 'text-orange-400', 3: 'text-amber-400', 4: 'text-blue-400', 5: 'text-[#00C805]' }

export default function ThemeCard({ theme }) {
  const [expanded, setExpanded] = useState(false)
  const { label, description, review_count, supporting_reviews = [] } = theme

  return (
    <div className="border border-gray-100 rounded-xl overflow-hidden">
      <div className="px-5 py-4 flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2.5 mb-1">
            <h3 className="font-black text-[#0D0D0D] text-sm leading-tight">{label}</h3>
            <span className="badge-green shrink-0">{review_count}</span>
          </div>
          <p className="text-gray-400 text-xs font-medium leading-relaxed">{description}</p>
        </div>

        {supporting_reviews.length > 0 && (
          <button
            type="button"
            onClick={() => setExpanded((p) => !p)}
            aria-expanded={expanded}
            className="shrink-0 flex items-center gap-1 text-[10px] font-black text-gray-300 hover:text-[#0D0D0D] uppercase tracking-widest transition-colors"
          >
            {expanded ? (
              <>Hide quotes <ChevronUp className="w-3 h-3" /></>
            ) : (
              <>Quotes ({supporting_reviews.length}) <ChevronDown className="w-3 h-3" /></>
            )}
          </button>
        )}
      </div>

      {expanded && (
        <div className="border-t border-gray-50 divide-y divide-gray-50 bg-gray-50/50">
          {supporting_reviews.map((r, i) => (
            <div key={i} className="px-5 py-3.5">
              <p className="text-xs text-gray-600 italic leading-relaxed mb-2">"{r.text}"</p>
              <span className={`text-xs font-bold ${STARS[r.rating] || 'text-gray-300'}`}>
                {'★'.repeat(r.rating)}{'☆'.repeat(5 - r.rating)}
                <span className="text-gray-300 font-medium ml-1">{r.rating}/5</span>
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
