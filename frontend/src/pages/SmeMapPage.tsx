import { useEffect, useState, useMemo } from 'react'
import { useDashboard } from '../hooks/useDashboard'
import type { SmeCoverage } from '../types'

export default function SmeMapPage() {
  const { fetchSmeCoverage } = useDashboard()
  const [data, setData] = useState<SmeCoverage[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchSmeCoverage().then(d => { setData(d); setLoading(false) }).catch(() => setLoading(false))
  }, [])

  const { smes, processes, matrix } = useMemo(() => {
    const smeSet = new Set<string>()
    const procSet = new Set<string>()
    const lookup: Record<string, Record<string, SmeCoverage>> = {}
    for (const d of data) {
      smeSet.add(d.source_sme_email)
      procSet.add(d.process_name)
      if (!lookup[d.source_sme_email]) lookup[d.source_sme_email] = {}
      lookup[d.source_sme_email][d.process_name] = d
    }
    const smeList = Array.from(smeSet).sort()
    const procList = Array.from(procSet).sort()
    const mat = smeList.map(sme => procList.map(proc => lookup[sme]?.[proc] ?? null))
    return { smes: smeList, processes: procList, matrix: mat }
  }, [data])

  // Processes with only 1 SME = concentration risk
  const singleSmeProcesses = useMemo(() => {
    const counts: Record<string, number> = {}
    for (const d of data) {
      counts[d.process_name] = (counts[d.process_name] || 0) + 1
    }
    return new Set(Object.entries(counts).filter(([, v]) => v === 1).map(([k]) => k))
  }, [data])

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">SME Coverage Map</h1>
          <p className="text-text-muted text-sm mt-1">Who knows what — identify knowledge concentration risks</p>
        </div>
        <button onClick={() => { setLoading(true); fetchSmeCoverage().then(d => { setData(d); setLoading(false) }) }}
          className="px-4 py-2 text-sm bg-surface border border-border rounded-lg hover:bg-surface-elevated text-text-secondary hover:text-text-primary transition">
          Refresh
        </button>
      </div>

      {singleSmeProcesses.size > 0 && (
        <div className="mb-5 p-4 bg-danger/10 border border-danger/20 rounded-xl">
          <p className="text-sm font-semibold text-danger mb-1">⚠ Knowledge Concentration Risk</p>
          <p className="text-xs text-text-secondary">
            {Array.from(singleSmeProcesses).join(', ')} {singleSmeProcesses.size === 1 ? 'has' : 'have'} only 1 SME documented.
            If this person leaves, all process knowledge is lost.
          </p>
        </div>
      )}

      {loading ? (
        <div className="h-64 bg-surface rounded-xl border border-border animate-pulse" />
      ) : !smes.length ? (
        <div className="text-center py-16">
          <p className="text-text-muted text-sm">No SME data available. Complete some interviews first.</p>
        </div>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-border">
          <table className="text-sm w-full">
            <thead>
              <tr className="bg-surface border-b border-border">
                <th className="px-4 py-3 text-left text-xs font-semibold text-text-muted uppercase tracking-wider min-w-[180px]">SME</th>
                {processes.map(p => (
                  <th key={p} className={`px-3 py-3 text-center text-xs font-semibold uppercase tracking-wider ${singleSmeProcesses.has(p) ? 'text-danger' : 'text-text-muted'}`}>
                    {p}
                    {singleSmeProcesses.has(p) && <span className="block text-[9px] text-danger">⚠ sole SME</span>}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {smes.map((sme, si) => (
                <tr key={sme} className={`border-b border-border/50 last:border-0 ${si % 2 === 0 ? 'bg-[#0d0d14]' : 'bg-surface'}`}>
                  <td className="px-4 py-3 font-medium text-text-primary">
                    <div>{sme.split('@')[0]}</div>
                    <div className="text-xs text-text-muted">{sme.includes('@') ? sme : ''}</div>
                  </td>
                  {matrix[si].map((cell, pi) => (
                    <td key={pi} className="px-2 py-2 text-center">
                      {cell ? (
                        <div className="group relative inline-block">
                          <div className="w-16 h-10 rounded-lg bg-primary/20 border border-primary/30 flex flex-col items-center justify-center cursor-default hover:bg-primary/30 transition">
                            <span className="text-xs font-bold text-primary">{cell.steps_contributed}</span>
                            <span className="text-[9px] text-text-muted">steps</span>
                          </div>
                          <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-1 hidden group-hover:block z-10 w-40 p-2 bg-surface-elevated border border-border rounded-lg shadow-lg text-xs text-left">
                            <p className="text-text-primary font-medium mb-1">{sme.split('@')[0]}</p>
                            <p className="text-text-muted">Steps: {cell.steps_contributed}</p>
                            <p className="text-text-muted">Sessions: {cell.session_count}</p>
                            <p className="text-text-muted">High confidence: {cell.pct_high_confidence}%</p>
                          </div>
                        </div>
                      ) : (
                        <div className="w-16 h-10 rounded-lg bg-surface-elevated border border-dashed border-border/50 flex items-center justify-center mx-auto">
                          <span className="text-[10px] text-text-muted">—</span>
                        </div>
                      )}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="mt-4 flex gap-4 text-xs text-text-muted">
        <span className="flex items-center gap-1.5">
          <span className="w-3 h-3 rounded bg-primary/20 border border-primary/30 inline-block" />
          Interviewed
        </span>
        <span className="flex items-center gap-1.5">
          <span className="w-3 h-3 rounded bg-surface-elevated border border-dashed border-border/50 inline-block" />
          Not interviewed
        </span>
      </div>
    </div>
  )
}
