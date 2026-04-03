import { useState } from 'react'
import { ArrowLeft, Mail } from 'lucide-react'
import ThemeCard from './ThemeCard'
import NotePreview from './NotePreview'
import SendEmailButton from './SendEmailButton'

export default function ResultsView({ runData, onBack }) {
  const { run_id, themes = [], note_md = '', word_count = 0, review_count = 0, week_ending = '', status } = runData
  const [recipientEmail, setRecipientEmail] = useState('')

  return (
    <div className="min-h-screen">
      {/* Dark header */}
      <div className="bg-[#0D0D0D] px-10 pt-10 pb-8">
        <button onClick={onBack} className="flex items-center gap-2 text-white/30 hover:text-white/70 text-sm font-semibold mb-6 transition-colors">
          <ArrowLeft className="w-4 h-4" /> Dashboard
        </button>
        <p className="text-white/40 text-[10px] font-black uppercase tracking-widest mb-2">Analysis Results</p>
        <h1 className="text-white font-black text-4xl leading-none tracking-tight mb-6">
          Week of {week_ending}
        </h1>

        {/* Stats row */}
        <div className="grid grid-cols-3 gap-4">
          <div className="bg-white/[0.04] border border-white/[0.06] rounded-xl px-5 py-4">
            <p className="text-[#00C805] font-black text-4xl leading-none">{review_count.toLocaleString()}</p>
            <p className="text-white/30 text-[10px] font-bold uppercase tracking-widest mt-2">Reviews</p>
          </div>
          <div className="bg-white/[0.04] border border-white/[0.06] rounded-xl px-5 py-4">
            <p className="text-white font-black text-4xl leading-none">{themes.length}</p>
            <p className="text-white/30 text-[10px] font-bold uppercase tracking-widest mt-2">Themes</p>
          </div>
          <div className="bg-white/[0.04] border border-white/[0.06] rounded-xl px-5 py-4">
            <p className="text-white font-black text-4xl leading-none">{word_count}</p>
            <p className="text-white/30 text-[10px] font-bold uppercase tracking-widest mt-2">Words in Note</p>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="px-10 py-8 space-y-6 max-w-4xl">
        {/* Themes */}
        <div className="bg-white rounded-2xl border border-gray-100 overflow-hidden">
          <div className="px-8 py-5 border-b border-gray-50">
            <h2 className="font-black text-[#0D0D0D] text-sm uppercase tracking-widest">Identified Themes</h2>
          </div>
          <div className="p-6 space-y-3">
            {themes.map((theme) => <ThemeCard key={theme.id} theme={theme} />)}
          </div>
        </div>

        {/* Note */}
        <NotePreview noteText={note_md} wordCount={word_count} />

        {/* Email */}
        <div className="bg-white rounded-2xl border border-gray-100 p-8">
          <div className="flex items-center gap-3 mb-5">
            <div className="w-8 h-8 bg-[#0D0D0D] rounded-xl flex items-center justify-center">
              <Mail className="w-4 h-4 text-white" />
            </div>
            <div>
              <h2 className="font-black text-[#0D0D0D]">Send Weekly Pulse</h2>
              <p className="text-gray-400 text-xs font-medium">Email this analysis to your team</p>
            </div>
          </div>
          <div className="mb-5">
            <label className="block text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1.5">
              Recipient Email
            </label>
            <input
              type="email"
              value={recipientEmail}
              onChange={(e) => setRecipientEmail(e.target.value)}
              placeholder="Leave blank to use EMAIL_TO from .env"
              className="w-full max-w-sm px-4 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-sm font-medium text-[#0D0D0D] placeholder:text-gray-300 focus:outline-none focus:ring-2 focus:ring-[#00C805]"
            />
          </div>
          <SendEmailButton
            runId={run_id}
            status={status || 'done'}
            recipientOverride={recipientEmail.trim() || null}
          />
        </div>
      </div>
    </div>
  )
}
