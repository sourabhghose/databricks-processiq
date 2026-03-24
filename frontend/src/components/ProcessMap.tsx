import { useEffect, useRef, useState } from 'react'
import mermaid from 'mermaid'

interface Props {
  diagramDefinition: string
  processName: string
  hasRegulatorySteps: boolean
}

mermaid.initialize({
  startOnLoad: false,
  theme: 'dark',
  themeVariables: {
    primaryColor: '#1a1a24',
    primaryTextColor: '#f1f5f9',
    primaryBorderColor: '#6366f1',
    lineColor: '#475569',
    background: '#0a0a0f',
    secondaryColor: '#1a2e1a',
    tertiaryColor: '#2a2a24',
    fontSize: '13px',
    fontFamily: 'Inter, ui-sans-serif, system-ui, -apple-system, sans-serif',
    edgeLabelBackground: '#111118',
    mainBkg: '#1a1a24',
    nodeBorder: '#6366f1',
    clusterBkg: '#111118',
    clusterBorder: '#2a2a3a',
    titleColor: '#f1f5f9',
  },
  flowchart: { curve: 'monotoneX', padding: 28, nodeSpacing: 40, rankSpacing: 60 },
})

export default function ProcessMap({ diagramDefinition, processName, hasRegulatorySteps }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!containerRef.current || !diagramDefinition) return
    setLoading(true)
    setError(null)

    const id = `mermaid-${Date.now()}`
    mermaid
      .render(id, diagramDefinition)
      .then(({ svg }) => {
        if (containerRef.current) containerRef.current.innerHTML = svg
        setLoading(false)
      })
      .catch((err) => {
        setError(String(err))
        setLoading(false)
      })
  }, [diagramDefinition])

  return (
    <div>
      {hasRegulatorySteps && (
        <div className="mb-3 p-3 bg-warning/10 border border-warning/20 rounded-lg text-sm text-warning">
          This process contains regulatory checkpoint steps (shown in orange).
        </div>
      )}
      {loading && (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin w-8 h-8 border-4 border-primary border-t-transparent rounded-full" />
        </div>
      )}
      {error && (
        <div className="p-4 bg-danger/10 border border-danger/20 rounded-lg">
          <p className="text-danger font-medium mb-2">Failed to render diagram</p>
          <pre className="text-xs text-danger/80 overflow-auto">{error}</pre>
        </div>
      )}
      <div ref={containerRef} className="mermaid-container overflow-auto min-h-[400px] bg-surface-elevated rounded-xl p-6" />
    </div>
  )
}
