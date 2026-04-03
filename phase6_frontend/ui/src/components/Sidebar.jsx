import { LayoutDashboard, History, Calendar } from 'lucide-react'

const NAV = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'history',   label: 'History',   icon: History },
  { id: 'schedule',  label: 'Schedule',  icon: Calendar },
]

export default function Sidebar({ currentView, onNavigate }) {
  return (
    <aside className="fixed inset-y-0 left-0 w-64 bg-[#0D0D0D] flex flex-col z-20">
      {/* Logo */}
      <div className="px-6 pt-7 pb-6 border-b border-white/[0.06]">
        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-lg bg-[#00C805] flex items-center justify-center shrink-0">
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
              <path d="M2.5 7L5.5 10.5L11.5 3.5" stroke="#0D0D0D" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
          </div>
          <div>
            <p className="text-white font-black text-sm leading-none tracking-tight">Groww</p>
            <p className="text-white/30 text-[10px] mt-0.5 font-medium">Reviews Analyzer</p>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-5 space-y-0.5">
        {NAV.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => onNavigate(id)}
            className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-semibold transition-all ${
              currentView === id
                ? 'bg-[#00C805] text-[#0D0D0D]'
                : 'text-white/40 hover:text-white hover:bg-white/5'
            }`}
          >
            <Icon className="w-4 h-4 shrink-0" />
            {label}
          </button>
        ))}
      </nav>

      {/* Footer */}
      <div className="px-6 py-4 border-t border-white/[0.06]">
        <p className="text-white/20 text-[10px] font-medium uppercase tracking-widest">Powered by Groq + Play Store</p>
      </div>
    </aside>
  )
}
