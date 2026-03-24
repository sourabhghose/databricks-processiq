import { useState } from 'react'
import type { GapRecord, FollowUpRecord } from '../types'
import StepsTable from './StepsTable'

interface Props {
  gaps: GapRecord[]
  followups: FollowUpRecord[]
  onGenerateFollowups: () => Promise<void>
  loading: boolean
}

export default function GapReport({ gaps, followups, onGenerateFollowups, loading }: Props) {
  const [copiedId, setCopiedId] = useState<string | null>(null)

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text)
    setCopiedId(id)
    setTimeout(() => setCopiedId(null), 2000)
  }

  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-semibold text-text-primary mb-3">Identified Gaps</h3>
        <StepsTable data={gaps} columns={[
          { key: 'process_name', label: 'Process' },
          { key: 'step_number', label: 'Step' },
          { key: 'step_description', label: 'Description' },
          { key: 'gap_reason', label: 'Gap Reason' },
          { key: 'source_sme_email', label: 'SME' },
        ]} />
      </div>

      <button onClick={onGenerateFollowups} disabled={loading || !gaps.length}
        className="px-4 py-2.5 bg-primary text-white rounded-lg text-sm font-medium hover:bg-primary-hover transition disabled:opacity-40 disabled:cursor-not-allowed">
        {loading ? 'Generating...' : 'Generate Follow-up Links'}
      </button>

      {followups.length > 0 && (
        <div>
          <h3 className="text-lg font-semibold text-text-primary mb-3">Follow-up Links</h3>
          <div className="space-y-2">
            {followups.map(f => (
              <div key={f.followup_id} className="p-3.5 bg-surface border border-border rounded-lg flex items-center justify-between hover:bg-surface-elevated transition">
                <div className="text-sm min-w-0">
                  <span className="font-medium text-text-primary">{f.process_name}</span>
                  <span className="text-text-muted mx-2">&middot;</span>
                  <span className="text-text-secondary">{f.sme_email}</span>
                  <span className="text-text-muted mx-2">&middot;</span>
                  <span className="text-text-muted">{f.gap_reason}</span>
                </div>
                <button onClick={() => copyToClipboard(f.followup_url, f.followup_id)}
                  className="px-3 py-1.5 text-xs font-medium bg-surface-elevated text-text-secondary rounded-lg hover:bg-border hover:text-text-primary transition ml-3 flex-shrink-0">
                  {copiedId === f.followup_id ? 'Copied!' : 'Copy Link'}
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
