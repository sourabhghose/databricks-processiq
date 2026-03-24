import type { AgentBricksStatus } from '../types'

interface Props {
  status: AgentBricksStatus | null
}

function StatusBadge({ value }: { value: string }) {
  const colorMap: Record<string, string> = {
    READY: 'bg-success/15 text-success',
    ONLINE: 'bg-success/15 text-success',
    CONFIGURED: 'bg-primary/15 text-primary',
    PROVISIONING: 'bg-warning/15 text-warning',
    NOT_CONFIGURED: 'bg-surface-elevated text-text-muted',
  }
  const color = colorMap[value] ?? 'bg-danger/15 text-danger'
  return <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${color}`}>{value.replace(/_/g, ' ')}</span>
}

export default function StatusBar({ status }: Props) {
  if (!status) return null

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
      {/* Knowledge Assistant */}
      <div className="p-5 bg-surface rounded-xl border border-border">
        <h4 className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-3">Knowledge Assistant</h4>
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="font-medium text-sm text-text-primary truncate">{status.ka_endpoint_name || 'Not configured'}</p>
            <div className="mt-2"><StatusBadge value={status.ka_status} /></div>
          </div>
          <div className="text-right flex-shrink-0">
            <p className="text-2xl font-bold text-text-primary">{status.ka_document_count}</p>
            <p className="text-xs text-text-muted">documents indexed</p>
          </div>
        </div>
        <p className="text-xs text-text-muted mt-3">
          RAG over AusNet SOPs and interview transcripts. Queried by the interview agent before each question to avoid re-asking documented steps.
        </p>
      </div>

      {/* Genie Space */}
      <div className="p-5 bg-surface rounded-xl border border-border">
        <h4 className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-3">Genie Space</h4>
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="font-medium text-sm text-text-primary">{(status as any).genie_space_name || 'Process Intelligence Explorer'}</p>
            <div className="mt-2"><StatusBadge value={status.genie_status} /></div>
          </div>
        </div>
        <p className="text-xs text-text-muted mt-3">
          Natural language SQL over extracted steps, gaps, and interview history. Use the explorer below to query your process data.
        </p>
      </div>
    </div>
  )
}
