interface Column {
  key: string
  label: string
  render?: (val: any, row: any) => React.ReactNode
}

interface Props {
  data: any[]
  columns: Column[]
}

const confidencePill = (val: string) => {
  const colors: Record<string, string> = {
    high: 'bg-success/15 text-success',
    medium: 'bg-warning/15 text-warning',
    low: 'bg-danger/15 text-danger',
  }
  return <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${colors[val] || 'bg-surface-elevated text-text-muted'}`}>{val}</span>
}

const statusBadge = (val: string) => {
  const colors: Record<string, string> = {
    complete: 'bg-success/15 text-success',
    in_progress: 'bg-warning/15 text-warning',
    pending: 'bg-surface-elevated text-text-muted',
  }
  return <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${colors[val] || 'bg-surface-elevated text-text-muted'}`}>{val?.replace('_', ' ')}</span>
}

export default function StepsTable({ data, columns }: Props) {
  if (!data.length) {
    return <p className="text-text-muted text-sm py-8 text-center">No data available</p>
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-border">
      <table className="min-w-full text-sm">
        <thead>
          <tr className="bg-surface border-b border-border">
            {columns.map(col => (
              <th key={col.key} className="px-4 py-3 text-left text-xs font-semibold text-text-muted uppercase tracking-wider">
                {col.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.map((row, i) => (
            <tr key={i} className={`hover:bg-surface-elevated transition border-b border-border/50 last:border-0 ${i % 2 === 0 ? 'bg-[#0d0d14]' : 'bg-surface'}`}>
              {columns.map(col => (
                <td key={col.key} className="px-4 py-3 text-text-secondary">
                  {col.render ? col.render(row[col.key], row) : (row[col.key] ?? <span className="text-text-muted">--</span>)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export { confidencePill, statusBadge }
