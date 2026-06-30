import { useState } from 'react'
import axios from 'axios'
import {
  Send, Copy, CheckCheck, AlertTriangle, Clock, ShieldCheck,
} from 'lucide-react'
import type { ProcessResult, RequestType } from '../types'

const TYPE_OPTIONS: { value: RequestType | ''; label: string }[] = [
  { value: '', label: 'Auto-classify (recommended)' },
  { value: 'HR_INQUIRY', label: 'HR Inquiry' },
  { value: 'CLINICAL_QUESTION', label: 'Clinical Question' },
  { value: 'INCIDENT_REPORT', label: 'Incident Report' },
  { value: 'MEETING_NOTES', label: 'Meeting Notes' },
  { value: 'POLICY_QUESTION', label: 'Policy Question' },
]

const TYPE_BADGE_STYLES: Record<RequestType, string> = {
  HR_INQUIRY:        'bg-blue-100 text-blue-800',
  CLINICAL_QUESTION: 'bg-purple-100 text-purple-800',
  INCIDENT_REPORT:   'bg-red-100 text-red-800',
  MEETING_NOTES:     'bg-amber-100 text-amber-800',
  POLICY_QUESTION:   'bg-emerald-100 text-emerald-800',
}

const TYPE_LABELS: Record<RequestType, string> = {
  HR_INQUIRY:        'HR Inquiry',
  CLINICAL_QUESTION: 'Clinical Question',
  INCIDENT_REPORT:   'Incident Report',
  MEETING_NOTES:     'Meeting Notes',
  POLICY_QUESTION:   'Policy Q&A',
}

// Toast notification state
function useToast() {
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' } | null>(null)
  const show = (message: string, type: 'success' | 'error' = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 3500)
  }
  return { toast, show }
}

export default function SubmitRequest() {
  const [text, setText] = useState('')
  const [requestType, setRequestType] = useState<RequestType | ''>('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<ProcessResult | null>(null)
  const [copied, setCopied] = useState(false)
  const { toast, show } = useToast()

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!text.trim()) return

    setLoading(true)
    setResult(null)

    try {
      const res = await axios.post<ProcessResult>('/api/process', {
        text: text.trim(),
        request_type: requestType || null,
      })
      setResult(res.data)
    } catch (err: unknown) {
      const msg = axios.isAxiosError(err)
        ? err.response?.data?.detail || 'Request failed'
        : 'Unexpected error'
      show(msg, 'error')
    } finally {
      setLoading(false)
    }
  }

  async function handleCopy() {
    if (!result?.response) return
    await navigator.clipboard.writeText(result.response)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
    show('Response copied to clipboard')
  }

  const confidencePct = result ? Math.round(result.confidence * 100) : 0
  const confidenceColor =
    confidencePct >= 90 ? 'bg-green-500' :
    confidencePct >= 85 ? 'bg-blue-500' :
    confidencePct >= 75 ? 'bg-amber-400' : 'bg-red-400'

  return (
    <div className="max-w-3xl space-y-6">
      {/* Toast */}
      {toast && (
        <div
          className={`fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg text-sm font-medium text-white transition-all ${
            toast.type === 'success' ? 'bg-green-600' : 'bg-red-600'
          }`}
        >
          {toast.message}
        </div>
      )}

      <div>
        <h2 className="text-2xl font-bold text-gray-900">Submit Request</h2>
        <p className="text-gray-500 text-sm mt-1">
          Describe your request and CareFlow AI will classify and respond automatically.
        </p>
      </div>

      {/* Input form */}
      <form onSubmit={handleSubmit} className="card space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Request Type
          </label>
          <select
            value={requestType}
            onChange={e => setRequestType(e.target.value as RequestType | '')}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            {TYPE_OPTIONS.map(opt => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Describe your request or paste content here
          </label>
          <textarea
            value={text}
            onChange={e => setText(e.target.value)}
            rows={8}
            placeholder={`Examples:\n• "What is our PTO carryover policy?"\n• "A client became agitated and knocked over a chair during group therapy this afternoon..."\n• Paste a meeting transcript to get structured action items`}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 resize-y"
          />
        </div>

        <button
          type="submit"
          disabled={loading || !text.trim()}
          className="btn-primary w-full justify-center py-2.5"
        >
          {loading ? (
            <>
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white" />
              Processing with AI...
            </>
          ) : (
            <>
              <Send className="w-4 h-4" />
              Submit Request
            </>
          )}
        </button>
      </form>

      {/* Results */}
      {result && (
        <div className="space-y-4">
          {/* Classification row */}
          <div className="card flex flex-wrap items-center gap-3">
            <span
              className={`badge text-sm px-3 py-1 font-semibold ${TYPE_BADGE_STYLES[result.request_type]}`}
            >
              {TYPE_LABELS[result.request_type]}
            </span>

            {result.human_review_required && (
              <span className="badge bg-amber-100 text-amber-800 gap-1">
                <AlertTriangle className="w-3 h-3" />
                Human Review Required
              </span>
            )}

            {result.redacted && (
              <span className="badge bg-orange-100 text-orange-800 gap-1">
                <ShieldCheck className="w-3 h-3" />
                HIPAA Filter Applied
              </span>
            )}

            <span className="badge bg-gray-100 text-gray-700 gap-1 ml-auto">
              <Clock className="w-3 h-3" />
              {result.time_saved}m saved
            </span>
          </div>

          {/* Confidence bar */}
          <div className="card">
            <div className="flex justify-between items-center mb-2">
              <span className="text-sm font-medium text-gray-700">AI Confidence</span>
              <span className="text-sm font-bold text-gray-900">{confidencePct}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2">
              <div
                className={`h-2 rounded-full transition-all ${confidenceColor}`}
                style={{ width: `${confidencePct}%` }}
              />
            </div>
            {result.reasoning && (
              <p className="text-xs text-gray-400 mt-2 italic">{result.reasoning}</p>
            )}
          </div>

          {/* AI Response */}
          <div className="card">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold text-gray-900">AI-Generated Response</h3>
              <button onClick={handleCopy} className="btn-secondary text-xs py-1 px-3">
                {copied ? (
                  <><CheckCheck className="w-3 h-3 text-green-600" /> Copied</>
                ) : (
                  <><Copy className="w-3 h-3" /> Copy</>
                )}
              </button>
            </div>
            <div className="text-sm text-gray-700 leading-relaxed whitespace-pre-wrap bg-gray-50 rounded-lg p-4 border border-gray-100">
              {result.response}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
