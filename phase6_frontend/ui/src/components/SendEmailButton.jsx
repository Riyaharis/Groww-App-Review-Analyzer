import { useState } from 'react'
import { sendEmail } from '../api'
import { Send, Loader2, CheckCircle, AlertCircle } from 'lucide-react'

export default function SendEmailButton({ runId, status, recipientOverride = null }) {
  const [sending, setSending] = useState(false)
  const [toast, setToast] = useState(null)

  const isDone = status === 'done'

  async function handleSend() {
    if (!isDone || sending) return
    setSending(true)
    setToast(null)
    try {
      const result = await sendEmail(runId, recipientOverride)
      if (result.status === 'sent') {
        setToast({ ok: true, message: 'Email sent successfully!' })
      } else {
        setToast({ ok: true, message: `Draft saved to: ${result.draft_path}` })
      }
    } catch (err) {
      setToast({ ok: false, message: `Failed to send email: ${err.message}` })
    } finally {
      setSending(false)
    }
  }

  return (
    <div>
      <button
        type="button"
        onClick={handleSend}
        disabled={!isDone || sending}
        className="btn-green"
      >
        {sending
          ? <><Loader2 className="w-4 h-4 animate-spin" /> Sending…</>
          : <><Send className="w-4 h-4" /> Send Now</>
        }
      </button>

      {!isDone && (
        <p className="mt-2 text-xs text-gray-300 font-medium">Analysis must complete before sending</p>
      )}

      {toast && (
        <div
          role="status"
          aria-live="polite"
          className={`mt-4 flex items-start gap-3 px-5 py-4 rounded-xl border text-sm font-semibold ${
            toast.ok
              ? 'bg-[#00C805]/5 border-[#00C805]/20 text-[#007803]'
              : 'bg-red-50 border-red-100 text-red-600'
          }`}
        >
          {toast.ok
            ? <CheckCircle className="w-4 h-4 shrink-0 mt-0.5" />
            : <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />}
          {toast.message}
        </div>
      )}
    </div>
  )
}
