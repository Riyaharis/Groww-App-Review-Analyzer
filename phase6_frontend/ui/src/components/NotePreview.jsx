import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import { Copy, Check } from 'lucide-react'

export default function NotePreview({ noteText = '', wordCount }) {
  const [copied, setCopied] = useState(false)
  const count = wordCount ?? (noteText.trim() ? noteText.trim().split(/\s+/).length : 0)

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(noteText)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {}
  }

  return (
    <div className="bg-white rounded-2xl border border-gray-100 overflow-hidden">
      <div className="px-8 py-5 border-b border-gray-50 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <h2 className="font-black text-[#0D0D0D] text-sm uppercase tracking-widest">Note Preview</h2>
          <span
            className="badge-gray"
            aria-label={`${count} words`}
          >
            {count} words
          </span>
        </div>
        <button
          type="button"
          onClick={handleCopy}
          aria-label="Copy note to clipboard"
          className={`flex items-center gap-1.5 text-xs font-black uppercase tracking-widest px-3 py-2 rounded-xl transition-all ${
            copied
              ? 'bg-[#00C805]/10 text-[#007803]'
              : 'text-gray-300 hover:text-[#0D0D0D] hover:bg-gray-50'
          }`}
        >
          {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
          {copied ? 'Copied!' : 'Copy'}
        </button>
      </div>

      <div className="px-8 py-6 note-body">
        <ReactMarkdown>{noteText}</ReactMarkdown>
      </div>
    </div>
  )
}
