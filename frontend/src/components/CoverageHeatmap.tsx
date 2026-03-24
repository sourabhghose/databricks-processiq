import { useMemo } from 'react'
import type { CoverageData } from '../types'

interface Props {
  data: CoverageData[]
}

const DIMENSIONS = ['TRIGGER', 'STEPS', 'OWNERS', 'SYSTEMS', 'DECISIONS', 'EXCEPTIONS', 'HANDOFFS']

function getColor(val: number): string {
  if (val >= 0.75) return 'bg-success/80'
  if (val >= 0.25) return 'bg-warning/80'
  return 'bg-danger/80'
}

function getLabel(val: number): string {
  if (val >= 1) return '100%'
  if (val >= 0.5) return '50%'
  return '0%'
}

export default function CoverageHeatmap({ data }: Props) {
  const { processes, matrix } = useMemo(() => {
    const processSet = new Set<string>()
    const lookup: Record<string, Record<string, number>> = {}
    for (const d of data) {
      processSet.add(d.process_name)
      if (!lookup[d.process_name]) lookup[d.process_name] = {}
      lookup[d.process_name][d.dimension] = parseFloat(String(d.coverage))
    }
    const procs = Array.from(processSet).sort()
    const mat = procs.map(p => DIMENSIONS.map(d => lookup[p]?.[d] ?? 0))
    return { processes: procs, matrix: mat }
  }, [data])

  if (!processes.length) {
    return <p className="text-text-muted text-sm py-8 text-center">No coverage data available. Complete some interviews first.</p>
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-border">
      <table className="text-sm w-full">
        <thead>
          <tr className="bg-surface border-b border-border">
            <th className="px-4 py-3 text-left text-xs font-semibold text-text-muted uppercase tracking-wider">Process</th>
            {DIMENSIONS.map(d => (
              <th key={d} className="px-3 py-3 text-center text-xs font-semibold text-text-muted uppercase tracking-wider">{d}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {processes.map((p, pi) => (
            <tr key={p} className={`border-b border-border/50 last:border-0 ${pi % 2 === 0 ? 'bg-[#0d0d14]' : 'bg-surface'}`}>
              <td className="px-4 py-3 font-medium text-text-primary">{p}</td>
              {matrix[pi].map((val, di) => (
                <td key={di} className="px-2 py-2">
                  <div className={`w-16 h-10 rounded-lg flex items-center justify-center text-white text-xs font-bold mx-auto ${getColor(val)}`}>
                    {getLabel(val)}
                  </div>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
