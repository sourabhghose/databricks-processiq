import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useDashboard } from '../hooks/useDashboard'
import StepsTable, { statusBadge } from '../components/StepsTable'

export default function SessionsPage() {
  const { sessions, fetchSessions, runExtraction, resetSession } = useDashboard()
  const navigate = useNavigate()
  const [extractingSession, setExtractingSession] = useState<string | null>(null)
  const [toast, setToast] = useState<string | null>(null)

  useEffect(() => { fetchSessions() }, [])

  const handleExtract = async (sessionId: string, processName: string) => {
    setExtractingSession(sessionId)
    try {
      const r = await runExtraction(sessionId)
      setToast(r.message || `Extraction started for "${processName}". Refresh in ~60s.`)
      await fetchSessions()
    } finally {
      setExtractingSession(null)
    }
  }

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Interview Sessions</h1>
          <p className="text-text-muted text-sm mt-1">Manage and review all interview sessions</p>
        </div>
        <button onClick={fetchSessions}
          className="px-4 py-2 text-sm bg-surface border border-border rounded-lg hover:bg-surface-elevated text-text-secondary hover:text-text-primary transition">
          Refresh
        </button>
      </div>

      {toast && (
        <div className="mb-5 p-3.5 bg-primary/10 border border-primary/20 rounded-lg text-sm text-primary flex items-center justify-between">
          <span>{toast}</span>
          <button onClick={() => setToast(null)} className="text-xs opacity-70 hover:opacity-100 ml-3">Dismiss</button>
        </div>
      )}

      <StepsTable data={sessions} columns={[
        { key: 'process_name', label: 'Process' },
        { key: 'sme_email', label: 'SME' },
        { key: 'status', label: 'Status', render: (v: string) => statusBadge(v) },
        { key: 'created_at', label: 'Started', render: (v: string) => <span className="text-text-muted">{new Date(v).toLocaleDateString()}</span> },
        { key: 'step_count', label: 'Steps' },
        {
          key: 'session_id',
          label: 'Actions',
          render: (_: string, row: any) => (
            <div className="flex gap-2">
              {row.status === 'in_progress' ? (
                <button
                  onClick={() => navigate(`/interview?process=${encodeURIComponent(row.process_name)}&prior_session=${row.session_id}`)}
                  className="px-3 py-1.5 text-xs font-medium bg-primary text-white rounded-lg hover:bg-primary-hover transition">
                  Resume
                </button>
              ) : (
                <button
                  onClick={() => navigate(`/interview?process=${encodeURIComponent(row.process_name)}&prior_session=${row.session_id}`)}
                  className="px-3 py-1.5 text-xs font-medium bg-surface-elevated text-text-secondary rounded-lg hover:bg-border hover:text-text-primary transition">
                  View
                </button>
              )}
              {row.status === 'complete' && (
                <button
                  onClick={() => handleExtract(row.session_id, row.process_name)}
                  disabled={extractingSession === row.session_id}
                  className="px-3 py-1.5 text-xs font-medium bg-success/10 text-success rounded-lg hover:bg-success/20 transition disabled:opacity-50">
                  {extractingSession === row.session_id ? 'Extracting…' : 'Extract Steps'}
                </button>
              )}
              <button
                onClick={async () => {
                  if (!confirm(`Edit session for "${row.process_name}"? This will delete all extracted steps, gaps, and follow-ups for this session.`)) return
                  await resetSession(row.session_id)
                  await fetchSessions()
                  navigate(`/interview?process=${encodeURIComponent(row.process_name)}&prior_session=${row.session_id}`)
                }}
                className="px-3 py-1.5 text-xs font-medium bg-warning/10 text-warning rounded-lg hover:bg-warning/20 transition">
                Edit
              </button>
            </div>
          ),
        },
      ]} />
    </div>
  )
}
