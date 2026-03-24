import { useEffect, useState, useMemo } from 'react'
import axios from 'axios'
import { useDashboard } from '../hooks/useDashboard'
import type { ProcessStep } from '../types'

function StepCard({ step, highlight }: { step: ProcessStep; highlight?: 'only-left' | 'only-right' | 'both' }) {
  const bg = highlight === 'only-left' ? 'border-l-2 border-primary bg-primary/5'
    : highlight === 'only-right' ? 'border-l-2 border-success bg-success/5'
    : 'border-l-2 border-border'
  return (
    <div className={`p-3 rounded-lg ${bg} mb-2`}>
      <div className="flex items-start gap-2">
        <span className="text-xs font-bold text-text-muted min-w-[20px]">{step.step_number}</span>
        <div className="flex-1">
          <p className="text-sm text-text-primary">{step.step_description}</p>
          <div className="flex flex-wrap gap-2 mt-1">
            {step.step_owner && <span className="text-[10px] bg-surface-elevated px-1.5 py-0.5 rounded text-text-muted">👤 {step.step_owner}</span>}
            {step.system_used && <span className="text-[10px] bg-surface-elevated px-1.5 py-0.5 rounded text-text-muted">💻 {step.system_used}</span>}
            {step.is_decision_point && <span className="text-[10px] bg-warning/10 px-1.5 py-0.5 rounded text-warning">⬡ Decision</span>}
            {step.regulatory_checkpoint && <span className="text-[10px] bg-danger/10 px-1.5 py-0.5 rounded text-danger">⚠ Regulatory</span>}
          </div>
        </div>
      </div>
    </div>
  )
}

export default function ComparePage() {
  const { processes, fetchProcesses } = useDashboard()
  const [processA, setProcessA] = useState('')
  const [processB, setProcessB] = useState('')
  const [stepsA, setStepsA] = useState<ProcessStep[]>([])
  const [stepsB, setStepsB] = useState<ProcessStep[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => { fetchProcesses() }, [])

  const handleCompare = async () => {
    if (!processA || !processB) return
    setLoading(true)
    try {
      const [resA, resB] = await Promise.all([
        axios.get('/api/dashboard/steps', { params: { process_name: processA } }),
        axios.get('/api/dashboard/steps', { params: { process_name: processB } }),
      ])
      setStepsA(resA.data)
      setStepsB(resB.data)
    } finally {
      setLoading(false)
    }
  }

  const stats = useMemo(() => {
    if (!stepsA.length && !stepsB.length) return null
    const ownersA = new Set(stepsA.map(s => s.step_owner).filter(Boolean))
    const ownersB = new Set(stepsB.map(s => s.step_owner).filter(Boolean))
    const systemsA = new Set(stepsA.map(s => s.system_used).filter(Boolean))
    const systemsB = new Set(stepsB.map(s => s.system_used).filter(Boolean))
    return {
      stepsA: stepsA.length, stepsB: stepsB.length,
      decisionsA: stepsA.filter(s => s.is_decision_point).length,
      decisionsB: stepsB.filter(s => s.is_decision_point).length,
      regA: stepsA.filter(s => s.regulatory_checkpoint).length,
      regB: stepsB.filter(s => s.regulatory_checkpoint).length,
      ownersA: ownersA.size, ownersB: ownersB.size,
      sharedOwners: [...ownersA].filter(o => ownersB.has(o!)),
      sharedSystems: [...systemsA].filter(s => systemsB.has(s!)),
    }
  }, [stepsA, stepsB])

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-text-primary">Process Comparison</h1>
        <p className="text-text-muted text-sm mt-1">Side-by-side structural comparison of two processes</p>
      </div>

      <div className="flex gap-3 mb-6">
        <select value={processA} onChange={e => setProcessA(e.target.value)}
          className="flex-1 px-3 py-2 bg-surface border border-border rounded-lg text-text-primary text-sm focus:outline-none focus:border-primary">
          <option value="">Select Process A...</option>
          {processes.map(p => <option key={p} value={p}>{p}</option>)}
        </select>
        <select value={processB} onChange={e => setProcessB(e.target.value)}
          className="flex-1 px-3 py-2 bg-surface border border-border rounded-lg text-text-primary text-sm focus:outline-none focus:border-primary">
          <option value="">Select Process B...</option>
          {processes.map(p => <option key={p} value={p}>{p}</option>)}
        </select>
        <button onClick={handleCompare} disabled={!processA || !processB || loading}
          className="px-5 py-2 bg-primary text-white rounded-lg text-sm font-medium hover:bg-primary-hover transition disabled:opacity-50">
          {loading ? 'Loading…' : 'Compare'}
        </button>
      </div>

      {stats && (
        <div className="grid grid-cols-4 gap-3 mb-6">
          {[
            { label: 'Steps', a: stats.stepsA, b: stats.stepsB },
            { label: 'Decision Points', a: stats.decisionsA, b: stats.decisionsB },
            { label: 'Regulatory Steps', a: stats.regA, b: stats.regB },
            { label: 'Unique Owners', a: stats.ownersA, b: stats.ownersB },
          ].map(({ label, a, b }) => (
            <div key={label} className="p-3 bg-surface rounded-xl border border-border">
              <p className="text-xs text-text-muted mb-2">{label}</p>
              <div className="flex justify-between">
                <span className="text-lg font-bold text-primary">{a}</span>
                <span className="text-xs text-text-muted self-center">vs</span>
                <span className="text-lg font-bold text-success">{b}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {stats && (stats.sharedOwners.length > 0 || stats.sharedSystems.length > 0) && (
        <div className="mb-6 p-4 bg-surface rounded-xl border border-border">
          <p className="text-sm font-semibold text-text-primary mb-2">Shared Resources</p>
          {stats.sharedOwners.length > 0 && (
            <p className="text-xs text-text-muted mb-1">
              <span className="text-text-secondary">Shared owners:</span> {stats.sharedOwners.join(', ')}
            </p>
          )}
          {stats.sharedSystems.length > 0 && (
            <p className="text-xs text-text-muted">
              <span className="text-text-secondary">Shared systems:</span> {stats.sharedSystems.join(', ')}
            </p>
          )}
        </div>
      )}

      {(stepsA.length > 0 || stepsB.length > 0) && (
        <div className="grid grid-cols-2 gap-4">
          <div>
            <h3 className="text-sm font-semibold text-primary mb-3 flex items-center gap-2">
              <span className="w-3 h-3 rounded-sm bg-primary inline-block" />
              {processA} ({stepsA.length} steps)
            </h3>
            {stepsA.map(s => <StepCard key={s.step_number} step={s} highlight="only-left" />)}
          </div>
          <div>
            <h3 className="text-sm font-semibold text-success mb-3 flex items-center gap-2">
              <span className="w-3 h-3 rounded-sm bg-success inline-block" />
              {processB} ({stepsB.length} steps)
            </h3>
            {stepsB.map(s => <StepCard key={s.step_number} step={s} highlight="only-right" />)}
          </div>
        </div>
      )}

      {!stepsA.length && !stepsB.length && processA && processB && !loading && (
        <div className="text-center py-12 text-text-muted text-sm">
          No steps found for the selected processes.
        </div>
      )}
    </div>
  )
}
