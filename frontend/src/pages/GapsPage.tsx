import { useEffect, useState } from 'react'
import axios from 'axios'
import { useDashboard } from '../hooks/useDashboard'
import type { EnrichedGap, FollowUpRecord } from '../types'

function PriorityBadge({ score }: { score: number }) {
  if (score >= 60) return <span className="px-2 py-0.5 text-xs font-bold bg-danger/20 text-danger rounded">P1 · {score}</span>
  if (score >= 40) return <span className="px-2 py-0.5 text-xs font-bold bg-warning/20 text-warning rounded">P2 · {score}</span>
  return <span className="px-2 py-0.5 text-xs font-bold bg-surface-elevated text-text-muted rounded">P3 · {score}</span>
}

export default function GapsPage() {
  const { fetchFollowups, generateFollowups, loading } = useDashboard()
  const [gaps, setGaps] = useState<EnrichedGap[]>([])
  const [followups, setFollowups] = useState<FollowUpRecord[]>([])
  const [gapsLoading, setGapsLoading] = useState(true)
  const [filter, setFilter] = useState<'all' | 'p1' | 'p2'>('all')

  useEffect(() => {
    axios.get('/api/dashboard/enriched-gaps').then(r => { setGaps(r.data); setGapsLoading(false) }).catch(() => setGapsLoading(false))
    axios.get('/api/dashboard/followups').then(r => setFollowups(r.data)).catch(() => {})
  }, [])

  const filtered = gaps.filter(g => {
    if (filter === 'p1') return g.priority_score >= 60
    if (filter === 'p2') return g.priority_score >= 40 && g.priority_score < 60
    return true
  })

  const p1Count = gaps.filter(g => g.priority_score >= 60).length
  const p2Count = gaps.filter(g => g.priority_score >= 40 && g.priority_score < 60).length

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Gap Report</h1>
          <p className="text-text-muted text-sm mt-1">Prioritized by impact — fix P1 gaps first</p>
        </div>
        <button
          onClick={() => generateFollowups().then(() => axios.get('/api/dashboard/followups').then(r => setFollowups(r.data)))}
          disabled={loading}
          className="px-4 py-2 text-sm bg-primary text-white rounded-lg hover:bg-primary-hover transition disabled:opacity-50">
          {loading ? 'Generating…' : 'Generate Follow-ups'}
        </button>
      </div>

      <div className="flex gap-3 mb-5">
        {[
          { key: 'all', label: `All Gaps (${gaps.length})` },
          { key: 'p1', label: `P1 Critical (${p1Count})` },
          { key: 'p2', label: `P2 Important (${p2Count})` },
        ].map(f => (
          <button key={f.key} onClick={() => setFilter(f.key as any)}
            className={`px-3 py-1.5 text-xs font-medium rounded-lg transition ${filter === f.key ? 'bg-primary text-white' : 'bg-surface border border-border text-text-secondary hover:text-text-primary'}`}>
            {f.label}
          </button>
        ))}
      </div>

      {gapsLoading ? (
        <div className="space-y-3">
          {[...Array(5)].map((_, i) => <div key={i} className="h-16 bg-surface rounded-xl border border-border animate-pulse" />)}
        </div>
      ) : !filtered.length ? (
        <p className="text-center py-12 text-text-muted text-sm">No gaps found for this filter.</p>
      ) : (
        <div className="space-y-2">
          {filtered.map((g, i) => (
            <div key={i} className="p-4 bg-surface rounded-xl border border-border hover:border-primary/20 transition">
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1 flex-wrap">
                    <span className="text-xs font-semibold text-primary bg-primary/10 px-2 py-0.5 rounded">{g.process_name}</span>
                    <span className="text-xs text-text-muted">Step {g.step_number}</span>
                    <PriorityBadge score={g.priority_score} />
                  </div>
                  <p className="text-sm text-text-primary truncate">{g.step_description}</p>
                  <p className="text-xs text-warning mt-1">{g.gap_reason}</p>
                  <p className="text-xs text-text-muted mt-0.5">{g.source_sme_email}</p>
                </div>
                <a href={`/interview?process=${encodeURIComponent(g.process_name)}&followup=true&prior_session=${g.session_id}`}
                  className="flex-shrink-0 px-3 py-1.5 text-xs font-medium bg-primary/10 text-primary rounded-lg hover:bg-primary/20 transition">
                  Follow-up →
                </a>
              </div>
            </div>
          ))}
        </div>
      )}

      {followups.length > 0 && (
        <div className="mt-8">
          <h2 className="text-lg font-semibold text-text-primary mb-4">Pending Follow-ups ({followups.length})</h2>
          <div className="space-y-2">
            {followups.map(f => (
              <div key={f.followup_id} className="p-4 bg-surface rounded-xl border border-border flex items-center justify-between gap-3">
                <div>
                  <span className="text-xs font-semibold text-primary bg-primary/10 px-2 py-0.5 rounded mr-2">{f.process_name}</span>
                  <span className="text-xs text-text-muted">{f.sme_email}</span>
                  <p className="text-sm text-text-primary mt-1">{f.gap_reason}</p>
                </div>
                <span className={`text-xs px-2 py-0.5 rounded font-medium ${f.status === 'pending' ? 'bg-warning/10 text-warning' : 'bg-success/10 text-success'}`}>
                  {f.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
