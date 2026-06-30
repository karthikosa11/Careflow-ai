import { useEffect, useState } from 'react'
import {
  PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer,
  LineChart, Line, XAxis, YAxis, CartesianGrid,
} from 'recharts'
import {
  Activity, Clock, AlertCircle, CheckCircle2, TrendingUp,
} from 'lucide-react'
import axios from 'axios'
import type { Metrics, ActivityItem, RequestType } from '../types'

// Color mapping for request types
const TYPE_COLORS: Record<string, string> = {
  HR_INQUIRY:        '#3b82f6',
  CLINICAL_QUESTION: '#8b5cf6',
  INCIDENT_REPORT:   '#ef4444',
  MEETING_NOTES:     '#f59e0b',
  POLICY_QUESTION:   '#10b981',
}

const TYPE_LABELS: Record<RequestType, string> = {
  HR_INQUIRY:        'HR Inquiry',
  CLINICAL_QUESTION: 'Clinical',
  INCIDENT_REPORT:   'Incident',
  MEETING_NOTES:     'Meeting Notes',
  POLICY_QUESTION:   'Policy Q&A',
}

const STATUS_STYLES: Record<string, string> = {
  COMPLETED: 'bg-green-100 text-green-800',
  APPROVED:  'bg-blue-100 text-blue-800',
  PENDING:   'bg-yellow-100 text-yellow-800',
  REJECTED:  'bg-red-100 text-red-800',
}

function MetricCard({
  title, value, subtitle, icon: Icon, color,
}: {
  title: string
  value: string | number
  subtitle: string
  icon: React.ElementType
  color: string
}) {
  return (
    <div className="card">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-gray-500 font-medium">{title}</p>
          <p className="text-3xl font-bold text-gray-900 mt-1">{value}</p>
          <p className="text-xs text-gray-400 mt-1">{subtitle}</p>
        </div>
        <div className={`p-3 rounded-xl ${color}`}>
          <Icon className="w-5 h-5 text-white" />
        </div>
      </div>
    </div>
  )
}

export default function MetricsDashboard() {
  const [metrics, setMetrics] = useState<Metrics | null>(null)
  const [activity, setActivity] = useState<ActivityItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        const [metricsRes, activityRes] = await Promise.all([
          axios.get<Metrics>('/api/metrics'),
          axios.get<ActivityItem[]>('/api/recent-activity'),
        ])
        setMetrics(metricsRes.data)
        setActivity(activityRes.data.slice(0, 5))
      } catch (err) {
        setError('Failed to load dashboard data. Is the backend running?')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600" />
      </div>
    )
  }

  if (error) {
    return (
      <div className="card border-red-200 bg-red-50">
        <p className="text-red-700 font-medium">{error}</p>
        <p className="text-red-500 text-sm mt-1">
          Start the backend: <code className="bg-red-100 px-1 rounded">cd backend && uvicorn main:app --reload --port 8000</code>
        </p>
      </div>
    )
  }

  const pieData = (metrics?.by_type || []).map(item => ({
    name: TYPE_LABELS[item.type as RequestType] || item.type,
    value: item.count,
    color: TYPE_COLORS[item.type] || '#6b7280',
  }))

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Dashboard</h2>
        <p className="text-gray-500 text-sm mt-1">AI workflow automation metrics for your team</p>
      </div>

      {/* Metric cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Total Requests"
          value={metrics?.total_all ?? 0}
          subtitle={`${metrics?.total_today ?? 0} today · ${metrics?.total_week ?? 0} this week`}
          icon={Activity}
          color="bg-blue-600"
        />
        <MetricCard
          title="Time Saved"
          value={`${metrics?.time_saved_minutes ?? 0}m`}
          subtitle="Estimated staff hours automated"
          icon={Clock}
          color="bg-purple-600"
        />
        <MetricCard
          title="Pending Review"
          value={metrics?.pending_count ?? 0}
          subtitle={`${metrics?.review_rate ?? 0}% of requests flagged`}
          icon={AlertCircle}
          color="bg-amber-500"
        />
        <MetricCard
          title="Approval Rate"
          value={`${metrics?.approval_rate ?? 100}%`}
          subtitle="Of reviewed items approved"
          icon={CheckCircle2}
          color="bg-emerald-600"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Pie chart */}
        <div className="card">
          <h3 className="text-base font-semibold text-gray-900 mb-4">Requests by Type</h3>
          {pieData.length === 0 ? (
            <div className="flex items-center justify-center h-48 text-gray-400 text-sm">
              No data yet — submit a request to see the breakdown
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  dataKey="value"
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  labelLine={false}
                >
                  {pieData.map((entry, i) => (
                    <Cell key={i} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Line chart */}
        <div className="card">
          <h3 className="text-base font-semibold text-gray-900 mb-4">Daily Request Trend</h3>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={metrics?.daily_trend || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Line
                type="monotone"
                dataKey="requests"
                stroke="#2563eb"
                strokeWidth={2}
                dot={{ fill: '#2563eb', r: 3 }}
                activeDot={{ r: 5 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recent Activity */}
      <div className="card">
        <h3 className="text-base font-semibold text-gray-900 mb-4">Recent Activity</h3>
        {activity.length === 0 ? (
          <p className="text-gray-400 text-sm text-center py-8">
            No requests yet. Go to <strong>Submit Request</strong> to get started.
          </p>
        ) : (
          <div className="divide-y divide-gray-100">
            {activity.map(item => (
              <div key={item.id} className="py-3 flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span
                      className="badge"
                      style={{
                        backgroundColor: TYPE_COLORS[item.request_type] + '20',
                        color: TYPE_COLORS[item.request_type],
                      }}
                    >
                      {TYPE_LABELS[item.request_type]}
                    </span>
                    <span className={`badge ${STATUS_STYLES[item.status] || 'bg-gray-100 text-gray-700'}`}>
                      {item.status}
                    </span>
                    {item.redacted && (
                      <span className="badge bg-orange-100 text-orange-700">HIPAA Filter Applied</span>
                    )}
                  </div>
                  <p className="text-sm text-gray-600 truncate">{item.input_text}</p>
                  <p className="text-xs text-gray-400 mt-0.5">
                    Confidence: {(item.confidence * 100).toFixed(0)}% ·{' '}
                    {item.time_saved}m saved ·{' '}
                    {new Date(item.created_at).toLocaleString()}
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
