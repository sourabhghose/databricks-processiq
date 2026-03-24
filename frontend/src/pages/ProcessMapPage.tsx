import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import axios from 'axios'
import type { ProcessMapResponse } from '../types'
import ProcessMap from '../components/ProcessMap'
import ProcessHeader from '../components/ProcessHeader'
import ProcessMapExportButton from '../components/ProcessMapExportButton'

export default function ProcessMapPage() {
  const { processName } = useParams<{ processName: string }>()
  const [data, setData] = useState<ProcessMapResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!processName) return
    setLoading(true)
    axios.get(`/api/process-map/${encodeURIComponent(processName)}`)
      .then(res => { setData(res.data); setError(null) })
      .catch(err => {
        if (err.response?.status === 404) {
          setError('not_found')
        } else {
          setError(err.message)
        }
      })
      .finally(() => setLoading(false))
  }, [processName])

  if (loading) {
    return (
      <div className="p-8 max-w-5xl mx-auto">
        <div className="animate-pulse space-y-4">
          <div className="h-8 bg-surface-elevated rounded w-1/3" />
          <div className="h-4 bg-surface-elevated rounded w-1/4" />
          <div className="h-96 bg-surface rounded-xl" />
        </div>
      </div>
    )
  }

  if (error === 'not_found') {
    return (
      <div className="p-8 max-w-5xl mx-auto text-center py-16">
        <div className="w-16 h-16 rounded-2xl bg-surface-elevated border border-border flex items-center justify-center mx-auto mb-4">
          <svg className="w-8 h-8 text-text-muted" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.5">
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7" />
          </svg>
        </div>
        <h1 className="text-2xl font-bold text-text-primary mb-3">No process map found</h1>
        <p className="text-text-muted mb-6">
          We don't have enough data for "{processName}" yet. Complete an interview to generate a process map.
        </p>
        <Link to={`/interview?process=${encodeURIComponent(processName || '')}`}
          className="px-5 py-2.5 bg-primary text-white rounded-lg font-medium hover:bg-primary-hover transition">
          Start Interview
        </Link>
      </div>
    )
  }

  if (error || !data) {
    return (
      <div className="p-8 max-w-5xl mx-auto text-center py-16">
        <p className="text-danger">Error loading process map: {error}</p>
      </div>
    )
  }

  return (
    <div className="p-8 max-w-5xl mx-auto">
      <div className="flex items-start justify-between">
        <ProcessHeader
          processName={data.process_name}
          nodeCount={data.node_count}
          edgeCount={data.edge_count}
          generatedAt={data.generated_at}
        />
        <ProcessMapExportButton processName={data.process_name} mermaidContent={data.mermaid} />
        <a
          href={`/api/process-map/${encodeURIComponent(data.process_name)}/sop`}
          download
          className="px-4 py-2 text-sm font-medium bg-success/10 text-success border border-success/20 rounded-lg hover:bg-success/20 transition flex items-center gap-2">
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          Export SOP
        </a>
      </div>
      <div className="mt-4 bg-surface rounded-xl border border-border p-5">
        <ProcessMap
          diagramDefinition={data.mermaid}
          processName={data.process_name}
          hasRegulatorySteps={data.has_regulatory_steps}
        />
      </div>
    </div>
  )
}
