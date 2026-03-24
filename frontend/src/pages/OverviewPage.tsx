import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useDashboard } from '../hooks/useDashboard'
import { statusBadge } from '../components/StepsTable'

export default function OverviewPage() {
  const { sessions, steps, gaps, processes, fetchSessions, fetchSteps, fetchGaps, fetchProcesses, resetSession } = useDashboard()
  const navigate = useNavigate()

  useEffect(() => {
    fetchSessions()
    fetchSteps()
    fetchGaps()
    fetchProcesses()
  }, [])

  const stats = [
    { label: 'Interview Sessions', value: sessions.length, color: 'from-primary/20 to-primary/5', iconBg: 'bg-primary/20', iconColor: 'text-primary' },
    { label: 'Steps Extracted', value: steps.length, color: 'from-success/20 to-success/5', iconBg: 'bg-success/20', iconColor: 'text-success' },
    { label: 'Processes Documented', value: processes.length, color: 'from-[#8b5cf6]/20 to-[#8b5cf6]/5', iconBg: 'bg-[#8b5cf6]/20', iconColor: 'text-[#8b5cf6]' },
    { label: 'Gaps Identified', value: gaps.length, color: 'from-warning/20 to-warning/5', iconBg: 'bg-warning/20', iconColor: 'text-warning' },
  ]

  const recentSessions = sessions.slice(0, 3)

  return (
    <div className="p-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-text-primary">Overview</h1>
        <p className="text-text-secondary text-sm mt-1">Process intelligence at a glance</p>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5 mb-8">
        {stats.map(stat => (
          <div key={stat.label} className={`relative overflow-hidden rounded-xl bg-gradient-to-br ${stat.color} border border-border p-5`}>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-text-secondary text-xs font-medium uppercase tracking-wider">{stat.label}</p>
                <p className="text-3xl font-bold text-text-primary mt-2">{stat.value}</p>
              </div>
              <div className={`w-10 h-10 rounded-lg ${stat.iconBg} flex items-center justify-center`}>
                <span className={`text-lg font-bold ${stat.iconColor}`}>#</span>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Two-column grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Sessions */}
        <div className="bg-surface rounded-xl border border-border p-6">
          <div className="flex items-center justify-between mb-5">
            <h2 className="text-lg font-semibold text-text-primary">Recent Sessions</h2>
            <button onClick={() => navigate('/sessions')} className="text-xs text-primary hover:text-primary-hover transition">
              View all
            </button>
          </div>
          {recentSessions.length === 0 ? (
            <p className="text-text-muted text-sm py-6 text-center">No sessions yet. Start an interview to begin.</p>
          ) : (
            <div className="space-y-3">
              {recentSessions.map(s => (
                <div key={s.session_id} className="flex items-center justify-between p-3.5 rounded-lg bg-surface-elevated/50 border border-border/50 hover:border-border transition">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-text-primary truncate">{s.process_name}</p>
                    <p className="text-xs text-text-muted mt-0.5">{s.sme_email} &middot; {new Date(s.created_at).toLocaleDateString()}</p>
                  </div>
                  <div className="flex items-center gap-2 ml-3 flex-shrink-0">
                    {statusBadge(s.status)}
                    <button
                      onClick={() => navigate(`/interview?process=${encodeURIComponent(s.process_name)}&prior_session=${s.session_id}`)}
                      className="px-3 py-1.5 text-xs font-medium rounded-lg bg-primary/10 text-primary hover:bg-primary/20 transition"
                    >
                      {s.status === 'in_progress' ? 'Resume' : 'View'}
                    </button>
                    <button
                      onClick={async () => {
                        if (!confirm(`Edit session for "${s.process_name}"? This will delete all extracted steps, gaps, and follow-ups for this session.`)) return
                        await resetSession(s.session_id)
                        await fetchSessions()
                        navigate(`/interview?process=${encodeURIComponent(s.process_name)}&prior_session=${s.session_id}`)
                      }}
                      className="px-3 py-1.5 text-xs font-medium rounded-lg bg-warning/10 text-warning hover:bg-warning/20 transition"
                    >
                      Edit
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Quick Actions */}
        <div className="bg-surface rounded-xl border border-border p-6">
          <h2 className="text-lg font-semibold text-text-primary mb-5">Quick Actions</h2>
          <div className="space-y-3">
            <button
              onClick={() => navigate('/interview')}
              className="w-full flex items-center gap-3 p-4 rounded-lg bg-primary/10 border border-primary/20 hover:bg-primary/15 hover:border-primary/30 transition group"
            >
              <div className="w-10 h-10 rounded-lg bg-primary/20 flex items-center justify-center group-hover:bg-primary/30 transition">
                <svg className="w-5 h-5 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
                </svg>
              </div>
              <div className="text-left">
                <p className="text-sm font-medium text-text-primary">Start New Interview</p>
                <p className="text-xs text-text-muted">Capture process knowledge from an SME</p>
              </div>
            </button>

            <button
              onClick={() => navigate('/maps')}
              className="w-full flex items-center gap-3 p-4 rounded-lg bg-[#8b5cf6]/10 border border-[#8b5cf6]/20 hover:bg-[#8b5cf6]/15 hover:border-[#8b5cf6]/30 transition group"
            >
              <div className="w-10 h-10 rounded-lg bg-[#8b5cf6]/20 flex items-center justify-center group-hover:bg-[#8b5cf6]/30 transition">
                <svg className="w-5 h-5 text-[#8b5cf6]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7" />
                </svg>
              </div>
              <div className="text-left">
                <p className="text-sm font-medium text-text-primary">View Process Maps</p>
                <p className="text-xs text-text-muted">Visualize documented process flows</p>
              </div>
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
