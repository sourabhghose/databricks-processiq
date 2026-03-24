import { useState, useEffect } from 'react'
import { useDashboard } from '../hooks/useDashboard'
import StepsTable, { confidencePill } from '../components/StepsTable'

export default function StepsPage() {
  const { steps, processes, fetchSteps, fetchProcesses } = useDashboard()
  const [processFilter, setProcessFilter] = useState('')

  useEffect(() => {
    fetchSteps()
    fetchProcesses()
  }, [])

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-text-primary">Process Steps</h1>
        <p className="text-text-muted text-sm mt-1">Extracted process steps from completed interviews</p>
      </div>

      <div className="flex gap-3 mb-5 items-end">
        <div>
          <label className="block text-xs text-text-muted mb-1.5 font-medium uppercase tracking-wider">Process</label>
          <select value={processFilter} onChange={e => { setProcessFilter(e.target.value); fetchSteps(e.target.value || undefined) }}
            className="px-3.5 py-2 bg-surface border border-border rounded-lg text-sm text-text-primary focus:ring-2 focus:ring-primary/50 focus:border-primary focus:outline-none">
            <option value="">All</option>
            {processes.map(p => <option key={p} value={p}>{p}</option>)}
          </select>
        </div>
        <button onClick={() => fetchSteps(processFilter || undefined)}
          className="px-4 py-2 text-sm bg-surface border border-border rounded-lg hover:bg-surface-elevated text-text-secondary hover:text-text-primary transition">
          Refresh
        </button>
      </div>

      <StepsTable data={steps} columns={[
        { key: 'process_name', label: 'Process' },
        { key: 'step_number', label: '#' },
        { key: 'step_description', label: 'Description' },
        { key: 'step_owner', label: 'Owner' },
        { key: 'system_used', label: 'System' },
        { key: 'confidence', label: 'Confidence', render: (v: string) => confidencePill(v) },
        { key: 'needs_followup', label: 'Follow-up', render: (v: boolean) => v ? <span className="text-danger font-medium">Yes</span> : <span className="text-text-muted">--</span> },
      ]} />
    </div>
  )
}
