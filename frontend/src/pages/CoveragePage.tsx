import { useEffect } from 'react'
import { useDashboard } from '../hooks/useDashboard'
import CoverageHeatmap from '../components/CoverageHeatmap'

export default function CoveragePage() {
  const { coverage, fetchCoverage } = useDashboard()

  useEffect(() => { fetchCoverage() }, [])

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Coverage Heatmap</h1>
          <p className="text-text-muted text-sm mt-1">Process documentation coverage across key dimensions</p>
        </div>
        <button onClick={fetchCoverage}
          className="px-4 py-2 text-sm bg-surface border border-border rounded-lg hover:bg-surface-elevated text-text-secondary hover:text-text-primary transition">
          Refresh
        </button>
      </div>
      <CoverageHeatmap data={coverage} />
    </div>
  )
}
