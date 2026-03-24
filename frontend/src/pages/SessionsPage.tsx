import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useDashboard } from '../hooks/useDashboard'
import StepsTable, { statusBadge } from '../components/StepsTable'

interface Turn {
  user_message: string
  agent_message: string
  timestamp: string
}

function TranscriptModal({ sessionId, processName, onClose, fetchTranscript }: {
  sessionId: string
  processName: string
  onClose: () => void
  fetchTranscript: (id: string) => Promise<Turn[]>
}) {
  const [turns, setTurns] = useState<Turn[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchTranscript(sessionId).then(t => { setTurns(t); setLoading(false) }).catch(() => setLoading(false))
  }, [sessionId])

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="bg-surface border border-border rounded-2xl w-full max-w-2xl max-h-[80vh] flex flex-col shadow-2xl">
        <div className="flex items-center justify-between p-5 border-b border-border">
          <div>
            <h2 className="text-lg font-bold text-text-primary">Interview Transcript</h2>
            <p className="text-sm text-text-muted">{processName}</p>
          </div>
          <button onClick={onClose} className="text-text-muted hover:text-text-primary p-1 rounded transition">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {loading ? (
            <div className="space-y-3">
              {[...Array(4)].map((_, i) => <div key={i} className="h-16 bg-surface-elevated rounded-xl animate-pulse" />)}
            </div>
          ) : !turns.length ? (
            <p className="text-center text-text-muted text-sm py-8">No transcript available for this session.</p>
          ) : (
            turns.map((turn, i) => (
              <div key={i} className="space-y-2">
                <div className="flex justify-end">
                  <div className="max-w-[80%] bg-primary/10 border border-primary/20 rounded-xl rounded-tr-sm px-4 py-2.5">
                    <p className="text-xs text-primary font-medium mb-1">SME</p>
                    <p className="text-sm text-text-primary">{turn.user_message}</p>
                  </div>
                </div>
                <div className="flex justify-start">
                  <div className="max-w-[80%] bg-surface-elevated border border-border rounded-xl rounded-tl-sm px-4 py-2.5">
                    <p className="text-xs text-text-muted font-medium mb-1">ProcessIQ</p>
                    <p className="text-sm text-text-secondary">{turn.agent_message}</p>
                  </div>
                </div>
                {i < turns.length - 1 && <hr className="border-border/30" />}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}

export default function SessionsPage() {
  const { sessions, fetchSessions, runExtraction, resetSession, fetchTranscript } = useDashboard()
  const navigate = useNavigate()
  const [extractingSession, setExtractingSession] = useState<string | null>(null)
  const [toast, setToast] = useState<string | null>(null)
  const [replaySession, setReplaySession] = useState<{ sessionId: string; processName: string } | null>(null)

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
            <div className="flex gap-2 flex-wrap">
              <button
                onClick={() => setReplaySession({ sessionId: row.session_id, processName: row.process_name })}
                className="px-3 py-1.5 text-xs font-medium bg-[#8b5cf6]/10 text-[#8b5cf6] rounded-lg hover:bg-[#8b5cf6]/20 transition">
                Replay
              </button>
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

      {replaySession && (
        <TranscriptModal
          sessionId={replaySession.sessionId}
          processName={replaySession.processName}
          onClose={() => setReplaySession(null)}
          fetchTranscript={fetchTranscript}
        />
      )}
    </div>
  )
}
