import { useEffect, useState } from 'react'
import { useDashboard } from '../hooks/useDashboard'
import type { RiskScore } from '../types'

function RiskGauge({ score }: { score: number }) {
  const color = score >= 60 ? 'text-danger' : score >= 30 ? 'text-warning' : 'text-success'
  const bgColor = score >= 60 ? 'bg-danger/10 border-danger/30' : score >= 30 ? 'bg-warning/10 border-warning/30' : 'bg-success/10 border-success/30'
  const label = score >= 60 ? 'HIGH' : score >= 30 ? 'MEDIUM' : 'LOW'
  return (
    <div className={`w-20 h-20 rounded-full border-2 ${bgColor} flex flex-col items-center justify-center`}>
      <span className={`text-2xl font-bold ${color}`}>{score}</span>
      <span className={`text-[10px] font-semibold ${color}`}>{label}</span>
    </div>
  )
}

function RiskFactor({ label, value, max, warn, danger }: { label: string; value: number; max: number; warn: number; danger: number }) {
  const pct = Math.min(100, (value / max) * 100)
  const color = value >= danger ? 'bg-danger' : value >= warn ? 'bg-warning' : 'bg-success'
  return (
    <div>
      <div className="flex justify-between text-xs mb-1">
        <span className="text-text-secondary">{label}</span>
        <span className="text-text-primary font-medium">{value}</span>
      </div>
      <div className="h-1.5 bg-surface-elevated rounded-full overflow-hidden">
        <div className={`h-full rounded-full ${color} transition-all`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

export default function RiskPage() {
  const { fetchRiskScores } = useDashboard()
  const [risks, setRisks] = useState<RiskScore[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchRiskScores().then(data => { setRisks(data); setLoading(false) }).catch(() => setLoading(false))
  }, [])

  const highRisk = risks.filter(r => r.risk_score >= 60)
  const medRisk = risks.filter(r => r.risk_score >= 30 && r.risk_score < 60)
  const lowRisk = risks.filter(r => r.risk_score < 30)

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Process Risk Scores</h1>
          <p className="text-text-muted text-sm mt-1">Fragility analysis — identifies single points of failure and documentation gaps</p>
        </div>
        <button onClick={() => { setLoading(true); fetchRiskScores().then(d => { setRisks(d); setLoading(false) }) }}
          className="px-4 py-2 text-sm bg-surface border border-border rounded-lg hover:bg-surface-elevated text-text-secondary hover:text-text-primary transition">
          Refresh
        </button>
      </div>

      {/* Summary bar */}
      {!loading && risks.length > 0 && (
        <div className="grid grid-cols-3 gap-4 mb-8">
          <div className="p-4 bg-danger/10 border border-danger/20 rounded-xl">
            <p className="text-3xl font-bold text-danger">{highRisk.length}</p>
            <p className="text-sm text-text-secondary mt-1">High Risk Processes</p>
          </div>
          <div className="p-4 bg-warning/10 border border-warning/20 rounded-xl">
            <p className="text-3xl font-bold text-warning">{medRisk.length}</p>
            <p className="text-sm text-text-secondary mt-1">Medium Risk Processes</p>
          </div>
          <div className="p-4 bg-success/10 border border-success/20 rounded-xl">
            <p className="text-3xl font-bold text-success">{lowRisk.length}</p>
            <p className="text-sm text-text-secondary mt-1">Low Risk Processes</p>
          </div>
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-48 bg-surface rounded-xl border border-border animate-pulse" />
          ))}
        </div>
      ) : !risks.length ? (
        <div className="text-center py-16">
          <p className="text-text-muted text-sm">No process data available. Complete some interviews first.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {risks.map(r => (
            <div key={r.process_name} className="p-5 bg-surface rounded-xl border border-border hover:border-primary/20 transition">
              <div className="flex items-start gap-4">
                <RiskGauge score={r.risk_score} />
                <div className="flex-1 min-w-0">
                  <h3 className="font-semibold text-text-primary truncate">{r.process_name}</h3>
                  <div className="flex gap-3 mt-1 mb-4">
                    <span className="text-xs text-text-muted">{r.total_steps} steps</span>
                    <span className="text-xs text-text-muted">{r.sme_count} SME{r.sme_count !== 1 ? 's' : ''}</span>
                    <span className="text-xs text-text-muted">{r.session_count} session{r.session_count !== 1 ? 's' : ''}</span>
                  </div>
                  <div className="space-y-2">
                    <RiskFactor label="Low Confidence Steps" value={r.low_confidence_steps} max={r.total_steps} warn={Math.ceil(r.total_steps * 0.1)} danger={Math.ceil(r.total_steps * 0.3)} />
                    <RiskFactor label="Missing Owners" value={r.missing_owners} max={r.total_steps} warn={Math.ceil(r.total_steps * 0.2)} danger={Math.ceil(r.total_steps * 0.5)} />
                    <RiskFactor label="Missing Systems" value={r.missing_systems} max={r.total_steps} warn={Math.ceil(r.total_steps * 0.2)} danger={Math.ceil(r.total_steps * 0.5)} />
                    <RiskFactor label="Needs Follow-up" value={r.followup_count} max={r.total_steps} warn={Math.ceil(r.total_steps * 0.2)} danger={Math.ceil(r.total_steps * 0.4)} />
                  </div>
                  {r.sme_count === 1 && (
                    <div className="mt-3 text-xs text-danger bg-danger/10 rounded px-2 py-1 inline-block">⚠ Single SME — knowledge concentration risk</div>
                  )}
                  {r.regulatory_count > 0 && r.exception_count === 0 && (
                    <div className="mt-2 text-xs text-warning bg-warning/10 rounded px-2 py-1 inline-block">⚠ Regulatory steps with no exception paths</div>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
