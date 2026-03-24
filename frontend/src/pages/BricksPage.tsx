import { useState, useEffect } from 'react'
import { useDashboard } from '../hooks/useDashboard'
import StatusBar from '../components/StatusBar'

const SAMPLE_QUESTIONS = [
  'Which processes have the most low-confidence steps?',
  'Show all SAP-dependent steps across all processes',
  'How many interviews are complete vs in progress?',
  'What are the gaps in the Fault Restoration process?',
  'Which process has the most steps?',
  'Show me all steps that need follow-up',
  'Which SMEs have been interviewed most recently?',
  'What percentage of steps are high confidence?',
  'Show all regulatory checkpoint steps',
  'What are the most common systems used across all processes?',
  'Show me the Network Switching process steps in order',
  'Which processes have incomplete interviews?',
  'List all gaps ordered by priority',
  'How many follow-up sessions are pending?',
  'Show steps where the owner is not documented',
]

function GenieChat({ queryGenie }: { queryGenie: (q: string) => Promise<any> }) {
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<any>(null)

  const ask = async (q: string) => {
    const trimmed = q.trim()
    if (!trimmed || loading) return
    setQuestion(trimmed)
    setLoading(true)
    setResult(null)
    try {
      const res = await queryGenie(trimmed)
      setResult(res)
    } catch (e: any) {
      setResult({ error: e?.response?.data?.error || e?.message || 'Request failed' })
    } finally {
      setLoading(false)
    }
  }

  const renderResult = () => {
    if (!result) return null
    if (result.error) {
      return (
        <div className="mt-4 p-3.5 bg-danger/5 border border-danger/20 rounded-lg text-xs text-danger">
          {result.error}
        </div>
      )
    }
    const attachments: any[] = result.attachments || []
    const queryResult = result.query_result

    return (
      <div className="mt-4 space-y-3">
        {attachments.map((att: any, i: number) => {
          if (att.text?.content) {
            return (
              <div key={i} className="p-3.5 bg-surface-elevated rounded-lg border border-border text-sm text-text-secondary whitespace-pre-wrap">
                {att.text.content}
              </div>
            )
          }
          if (att.query?.description) {
            return (
              <div key={i} className="p-3 bg-primary/5 border border-primary/20 rounded-lg text-xs text-text-muted font-mono">
                {att.query.description}
              </div>
            )
          }
          return null
        })}

        {queryResult && (() => {
          const statement = queryResult.statement_response || queryResult
          const schema = statement.manifest?.schema?.columns || []
          const rows = statement.result?.data_array || []
          if (!rows.length) return null
          return (
            <div className="overflow-x-auto rounded-lg border border-border">
              <table className="w-full text-xs">
                <thead className="bg-surface-elevated">
                  <tr>
                    {schema.map((col: any, i: number) => (
                      <th key={i} className="px-3 py-2 text-left font-semibold text-text-muted uppercase tracking-wider">
                        {col.name}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {rows.slice(0, 50).map((row: string[], ri: number) => (
                    <tr key={ri} className="hover:bg-surface-elevated/50">
                      {row.map((cell, ci) => (
                        <td key={ci} className="px-3 py-2 text-text-secondary">{cell ?? '—'}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
              {rows.length > 50 && (
                <div className="px-3 py-2 text-xs text-text-muted bg-surface-elevated border-t border-border">
                  Showing 50 of {rows.length} rows
                </div>
              )}
            </div>
          )
        })()}
      </div>
    )
  }

  return (
    <div className="p-5 bg-surface rounded-xl border border-border">
      <h3 className="font-semibold text-text-primary mb-1">Process Intelligence Explorer</h3>
      <p className="text-xs text-text-muted mb-4">
        Ask natural language questions about process steps, gaps, and interview history. Powered by Genie.
      </p>

      {/* Input */}
      <div className="flex gap-2 mb-4">
        <input
          type="text"
          value={question}
          onChange={e => setQuestion(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && ask(question)}
          placeholder="Ask a question about your processes…"
          className="flex-1 px-3.5 py-2.5 bg-background border border-border rounded-lg text-sm text-text-primary placeholder-text-muted focus:ring-2 focus:ring-primary/50 focus:border-primary focus:outline-none"
        />
        <button
          onClick={() => ask(question)}
          disabled={loading || !question.trim()}
          className="px-4 py-2.5 bg-primary text-white text-sm font-medium rounded-lg hover:bg-primary-hover transition disabled:opacity-40 whitespace-nowrap"
        >
          {loading ? 'Asking…' : 'Ask'}
        </button>
      </div>

      {/* Sample questions */}
      <div className="flex flex-wrap gap-2 mb-4">
        {SAMPLE_QUESTIONS.map((q, i) => (
          <button
            key={i}
            onClick={() => ask(q)}
            disabled={loading}
            className="px-2.5 py-1 text-xs bg-surface-elevated border border-border rounded-full text-text-secondary hover:text-primary hover:border-primary/40 hover:bg-primary/5 transition disabled:opacity-40"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Loading */}
      {loading && (
        <div className="flex items-center gap-2 text-xs text-text-muted">
          <svg className="animate-spin w-3.5 h-3.5" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
          Running query…
        </div>
      )}

      {renderResult()}
    </div>
  )
}

export default function BricksPage() {
  const { bricksStatus, processes, fetchBricksStatus, fetchProcesses, runSupervisor, queryGenie, loading } = useDashboard()
  const [supervisorResult, setSupervisorResult] = useState<any>(null)
  const [selectedProcess, setSelectedProcess] = useState('')

  useEffect(() => {
    fetchBricksStatus()
    fetchProcesses()
  }, [])

  const handleRunSupervisor = async () => {
    const result = await runSupervisor(selectedProcess || undefined)
    setSupervisorResult(result)
  }

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Agent Bricks</h1>
          <p className="text-text-muted text-sm mt-1">AI agent infrastructure status and management</p>
        </div>
        <button onClick={fetchBricksStatus}
          className="px-4 py-2 text-sm bg-surface border border-border rounded-lg hover:bg-surface-elevated text-text-secondary hover:text-text-primary transition">
          Refresh
        </button>
      </div>

      <StatusBar status={bricksStatus} />

      {/* Genie Chat */}
      <div className="mt-8">
        <GenieChat queryGenie={queryGenie} />
      </div>

      <div className="mt-6 grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="p-5 bg-surface rounded-xl border border-border">
          <h3 className="font-semibold text-text-primary mb-2">Document Upload</h3>
          <p className="text-xs text-text-muted mb-4">Upload SOPs and process docs to the UC Volume for KA indexing.</p>
          <input type="text" placeholder="/Volumes/process_intelligence/raw/documents/example.pdf"
            className="w-full px-3.5 py-2.5 bg-background border border-border rounded-lg text-sm text-text-primary placeholder-text-muted focus:ring-2 focus:ring-primary/50 focus:border-primary focus:outline-none mb-3" />
          <button className="px-4 py-2.5 bg-primary text-white text-sm font-medium rounded-lg hover:bg-primary-hover transition">
            Upload
          </button>
        </div>

        <div className="p-5 bg-surface rounded-xl border border-border">
          <h3 className="font-semibold text-text-primary mb-2">Run Gap Analysis</h3>
          <p className="text-xs text-text-muted mb-4">Trigger the Supervisor Agent to analyze gaps and generate follow-ups.</p>
          <select
            value={selectedProcess}
            onChange={e => setSelectedProcess(e.target.value)}
            className="w-full px-3.5 py-2.5 bg-background border border-border rounded-lg text-sm text-text-primary focus:ring-2 focus:ring-primary/50 focus:border-primary focus:outline-none mb-3">
            <option value="">All Processes</option>
            {processes.map(p => <option key={p} value={p}>{p}</option>)}
          </select>
          <button onClick={handleRunSupervisor} disabled={loading}
            className="px-4 py-2.5 bg-primary text-white text-sm font-medium rounded-lg hover:bg-primary-hover transition disabled:opacity-40">
            {loading ? 'Analyzing...' : 'Analyze'}
          </button>
          {supervisorResult && (
            <div className="mt-4 p-3.5 bg-surface-elevated rounded-lg border border-border text-xs">
              <pre className="whitespace-pre-wrap text-text-secondary">{supervisorResult.analysis}</pre>
              <div className="mt-2 text-text-muted">
                Gaps: {supervisorResult.gaps_found} &middot; Conflicts: {supervisorResult.conflicts_found} &middot; Auto-resolved: {supervisorResult.auto_resolved}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
