import { useEffect } from 'react'
import { useDashboard } from '../hooks/useDashboard'

export default function MapsPage() {
  const { processes, fetchProcesses } = useDashboard()

  useEffect(() => { fetchProcesses() }, [])

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Process Maps</h1>
          <p className="text-text-muted text-sm mt-1">Visual flow diagrams for documented processes</p>
        </div>
        <button onClick={fetchProcesses}
          className="px-4 py-2 text-sm bg-surface border border-border rounded-lg hover:bg-surface-elevated text-text-secondary hover:text-text-primary transition">
          Refresh
        </button>
      </div>

      {!processes.length ? (
        <div className="text-center py-16">
          <div className="w-16 h-16 rounded-2xl bg-surface-elevated border border-border flex items-center justify-center mx-auto mb-4">
            <svg className="w-8 h-8 text-text-muted" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.5">
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7" />
            </svg>
          </div>
          <p className="text-text-muted text-sm">No processes documented yet. Complete some interviews to generate maps.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {processes.map(p => (
            <div key={p} className="group p-5 bg-surface rounded-xl border border-border hover:border-primary/30 hover:bg-surface-elevated transition-all duration-200">
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center group-hover:bg-primary/20 transition">
                  <svg className="w-5 h-5 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M13.5 3H12H8C6.34315 3 5 4.34315 5 6V18C5 19.6569 6.34315 21 8 21H11M13.5 3L19 8.625M13.5 3V7.625C13.5 8.17728 13.9477 8.625 14.5 8.625H19M19 8.625V11.8125" />
                  </svg>
                </div>
                <h3 className="font-semibold text-text-primary">{p}</h3>
              </div>
              <a href={`/process-map/${encodeURIComponent(p)}`}
                className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium bg-primary/10 text-primary rounded-lg hover:bg-primary/20 transition">
                View Map
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                </svg>
              </a>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
