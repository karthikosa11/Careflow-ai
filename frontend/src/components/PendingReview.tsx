import { useEffect, useState } from 'react'
import axios from 'axios'
import { CheckCircle, XCircle, Edit3, Filter, ClipboardCheck } from 'lucide-react'
import type { PendingItem, RequestType } from '../types'

const TYPE_LABELS: Record<RequestType, string> = {
  HR_INQUIRY:        'HR Inquiry',
  CLINICAL_QUESTION: 'Clinical',
  INCIDENT_REPORT:   'Incident',
  MEETING_NOTES:     'Meeting Notes',
  POLICY_QUESTION:   'Policy Q&A',
}

const TYPE_COLORS: Record<RequestType, string> = {
  HR_INQUIRY:        '#3b82f6',
  CLINICAL_QUESTION: '#8b5cf6',
  INCIDENT_REPORT:   '#ef4444',
  MEETING_NOTES:     '#f59e0b',
  POLICY_QUESTION:   '#10b981',
}

export default function PendingReview() {
  const [items, setItems] = useState<PendingItem[]>([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState<RequestType | ''>('')
  const [editItem, setEditItem] = useState<PendingItem | null>(null)
  const [editText, setEditText] = useState('')
  const [actionLoading, setActionLoading] = useState<number | null>(null)
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' } | null>(null)

  function showToast(message: string, type: 'success' | 'error' = 'success') {
    setToast({ message, type })
    setTimeout(() => setToast(null), 3000)
  }

  async function loadItems() {
    try {
      const res = await axios.get<PendingItem[]>('/api/pending-review')
      setItems(res.data)
    } catch {
      showToast('Failed to load pending items', 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadItems() }, [])

  async function handleAction(id: number, action: 'approve' | 'reject' | 'edit', editedResponse?: string) {
    setActionLoading(id)
    try {
      await axios.post(`/api/review/${id}`, {
        action,
        edited_response: editedResponse,
      })
      showToast(`Request #${id} ${action}d successfully`)
      setEditItem(null)
      await loadItems()
    } catch {
      showToast(`Failed to ${action} request`, 'error')
    } finally {
      setActionLoading(null)
    }
  }

  const filtered = filter
    ? items.filter(i => i.request_type === filter)
    : items

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600" />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Toast */}
      {toast && (
        <div
          className={`fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg text-sm font-medium text-white ${
            toast.type === 'success' ? 'bg-green-600' : 'bg-red-600'
          }`}
        >
          {toast.message}
        </div>
      )}

      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Pending Review</h2>
          <p className="text-gray-500 text-sm mt-1">
            Requests flagged for human review (confidence &lt; 85%)
          </p>
        </div>

        {/* Filter dropdown */}
        <div className="flex items-center gap-2">
          <Filter className="w-4 h-4 text-gray-400" />
          <select
            value={filter}
            onChange={e => setFilter(e.target.value as RequestType | '')}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Types</option>
            <option value="HR_INQUIRY">HR Inquiry</option>
            <option value="CLINICAL_QUESTION">Clinical</option>
            <option value="INCIDENT_REPORT">Incident</option>
            <option value="MEETING_NOTES">Meeting Notes</option>
            <option value="POLICY_QUESTION">Policy Q&A</option>
          </select>
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="card text-center py-16">
          <ClipboardCheck className="w-12 h-12 text-green-400 mx-auto mb-3" />
          <p className="text-gray-500 font-medium">No items pending review</p>
          <p className="text-gray-400 text-sm mt-1">
            All requests have been reviewed, or no low-confidence requests have been submitted yet.
          </p>
        </div>
      ) : (
        <div className="card p-0 overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b border-gray-100">
              <tr>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">ID</th>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Type</th>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Request Preview</th>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Submitted</th>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Confidence</th>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {filtered.map(item => (
                <tr key={item.id} className="hover:bg-gray-50 transition-colors">
                  <td className="px-4 py-3 font-mono text-gray-500">#{item.id}</td>
                  <td className="px-4 py-3">
                    <span
                      className="badge font-medium"
                      style={{
                        backgroundColor: TYPE_COLORS[item.request_type] + '20',
                        color: TYPE_COLORS[item.request_type],
                      }}
                    >
                      {TYPE_LABELS[item.request_type]}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-gray-600 max-w-xs truncate">
                    {item.input_text}
                  </td>
                  <td className="px-4 py-3 text-gray-400 whitespace-nowrap">
                    {new Date(item.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <div className="w-16 bg-gray-200 rounded-full h-1.5">
                        <div
                          className="h-1.5 rounded-full bg-amber-400"
                          style={{ width: `${Math.round(item.confidence * 100)}%` }}
                        />
                      </div>
                      <span className="text-xs text-gray-500">
                        {Math.round(item.confidence * 100)}%
                      </span>
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => handleAction(item.id, 'approve')}
                        disabled={actionLoading === item.id}
                        className="btn-success"
                        title="Approve"
                      >
                        <CheckCircle className="w-3 h-3" />
                        Approve
                      </button>
                      <button
                        onClick={() => { setEditItem(item); setEditText(item.response) }}
                        disabled={actionLoading === item.id}
                        className="inline-flex items-center gap-1 px-3 py-1.5 bg-blue-600 text-white text-xs font-medium rounded-lg hover:bg-blue-700 transition-colors"
                        title="Edit & Approve"
                      >
                        <Edit3 className="w-3 h-3" />
                        Edit
                      </button>
                      <button
                        onClick={() => handleAction(item.id, 'reject')}
                        disabled={actionLoading === item.id}
                        className="btn-danger"
                        title="Reject"
                      >
                        <XCircle className="w-3 h-3" />
                        Reject
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Edit modal */}
      {editItem && (
        <div className="fixed inset-0 bg-black/40 z-40 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl w-full max-w-2xl space-y-4 p-6">
            <h3 className="text-lg font-semibold text-gray-900">Edit Response #{editItem.id}</h3>
            <p className="text-sm text-gray-500 bg-gray-50 rounded-lg p-3">{editItem.input_text}</p>
            <textarea
              value={editText}
              onChange={e => setEditText(e.target.value)}
              rows={10}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 resize-y"
            />
            <div className="flex justify-end gap-3">
              <button onClick={() => setEditItem(null)} className="btn-secondary">Cancel</button>
              <button
                onClick={() => handleAction(editItem.id, 'edit', editText)}
                className="btn-primary"
              >
                Save & Approve
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
