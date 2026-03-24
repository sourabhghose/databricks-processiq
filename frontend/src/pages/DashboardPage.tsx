import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Tab } from '@headlessui/react'
import { useDashboard } from '../hooks/useDashboard'
import StepsTable, { confidencePill, statusBadge } from '../components/StepsTable'
import GapReport from '../components/GapReport'
import CoverageHeatmap from '../components/CoverageHeatmap'
import StatusBar from '../components/StatusBar'

function classNames(...classes: string[]) {
  return classes.filter(Boolean).join(' ')
}

export default function DashboardPage() {
  const {
    sessions, steps, gaps, coverage, followups, processes, bricksStatus, loading,
    fetchSessions, fetchSteps, fetchGaps, fetchCoverage, fetchFollowups,
    fetchProcesses, fetchBricksStatus, generateFollowups, runSupervisor, runExtraction,
  } = useDashboard()

  const navigate = useNavigate()
  const [processFilter, setProcessFilter] = useState('')
  const [supervisorResult, setSupervisorResult] = useState<any>(null)
  const [extractionResult, setExtractionResult] = useState<any>(null)

  useEffect(() => { fetchSessions(); fetchProcesses() }, [])

  const tabs = ['Interviews', 'Process Steps', 'Gap Report', 'Coverage', 'Process Maps', 'Agent Bricks']

  const handleRunSupervisor = async (pn?: string) => {
    const result = await runSupervisor(pn)
    setSupervisorResult(result)
  }

  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      <h1 className="text-2xl font-bold text-navy mb-6">Dashboard</h1>

      <Tab.Group>
        <Tab.List className="flex space-x-1 rounded-xl bg-navy/10 p-1 mb-6">
          {tabs.map(t => (
            <Tab key={t} className={({ selected }) => classNames(
              'w-full rounded-lg py-2 text-sm font-medium leading-5 transition',
              selected ? 'bg-white text-navy shadow' : 'text-navy/60 hover:text-navy hover:bg-white/40'
            )}>
              {t}
            </Tab>
          ))}
        </Tab.List>

        <Tab.Panels>
          {/* Tab 1: Interviews */}
          <Tab.Panel>
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-lg font-semibold text-navy">Interview Sessions</h2>
              <div className="flex gap-2">
                <button onClick={fetchSessions} className="px-3 py-1.5 text-sm bg-white border rounded-lg hover:bg-gray-50">
                  Refresh
                </button>
                <button onClick={async () => { const r = await runExtraction(); setExtractionResult(r); fetchSessions() }}
                  disabled={loading}
                  className="px-3 py-1.5 text-sm bg-navy text-white rounded-lg hover:bg-navy-dark transition disabled:opacity-40">
                  {loading ? 'Extracting…' : 'Extract Steps'}
                </button>
              </div>
            </div>
            {extractionResult && (
              <div className="mb-4 p-3 bg-blue-50 border border-blue-200 rounded-lg text-sm text-blue-800">
                {extractionResult.message || `Extraction complete — ${extractionResult.steps_extracted} steps from ${extractionResult.sessions_processed} session(s).`}
                <button onClick={() => setExtractionResult(null)} className="ml-3 underline text-xs opacity-70">Dismiss</button>
              </div>
            )}
            <StepsTable data={sessions} columns={[
              { key: 'process_name', label: 'Process' },
              { key: 'sme_email', label: 'SME' },
              { key: 'status', label: 'Status', render: (v: string) => statusBadge(v) },
              { key: 'created_at', label: 'Started', render: (v: string) => new Date(v).toLocaleDateString() },
              { key: 'step_count', label: 'Steps Extracted' },
              {
                key: 'session_id',
                label: 'Actions',
                render: (_: string, row: any) => (
                  <div className="flex gap-2">
                    {row.status === 'in_progress' ? (
                      <button
                        onClick={() => navigate(`/interview?process=${encodeURIComponent(row.process_name)}&prior_session=${row.session_id}`)}
                        className="px-2 py-1 text-xs bg-navy text-white rounded hover:bg-navy-dark transition">
                        Resume
                      </button>
                    ) : (
                      <button
                        onClick={() => navigate(`/interview?process=${encodeURIComponent(row.process_name)}&prior_session=${row.session_id}`)}
                        className="px-2 py-1 text-xs bg-gray-100 text-gray-700 rounded hover:bg-gray-200 transition">
                        View
                      </button>
                    )}
                  </div>
                ),
              },
            ]} />
          </Tab.Panel>

          {/* Tab 2: Process Steps */}
          <Tab.Panel onFocus={() => fetchSteps()}>
            <div className="flex gap-3 mb-4 items-end">
              <div>
                <label className="block text-xs text-gray-500 mb-1">Process</label>
                <select value={processFilter} onChange={e => { setProcessFilter(e.target.value); fetchSteps(e.target.value || undefined) }}
                  className="px-3 py-1.5 border rounded-lg text-sm">
                  <option value="">All</option>
                  {processes.map(p => <option key={p} value={p}>{p}</option>)}
                </select>
              </div>
              <button onClick={() => fetchSteps(processFilter || undefined)} className="px-3 py-1.5 text-sm bg-white border rounded-lg hover:bg-gray-50">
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
              { key: 'needs_followup', label: 'Follow-up', render: (v: boolean) => v ? <span className="text-red-600 font-medium">Yes</span> : '—' },
            ]} />
          </Tab.Panel>

          {/* Tab 3: Gap Report */}
          <Tab.Panel onFocus={() => { fetchGaps(); fetchFollowups() }}>
            <GapReport gaps={gaps} followups={followups} onGenerateFollowups={generateFollowups} loading={loading} />
          </Tab.Panel>

          {/* Tab 4: Coverage Heatmap */}
          <Tab.Panel onFocus={() => fetchCoverage()}>
            <h2 className="text-lg font-semibold text-navy mb-4">Process Coverage Heatmap</h2>
            <CoverageHeatmap data={coverage} />
          </Tab.Panel>

          {/* Tab 5: Process Maps */}
          <Tab.Panel onFocus={() => fetchProcesses()}>
            <h2 className="text-lg font-semibold text-navy mb-4">Process Maps</h2>
            {!processes.length ? (
              <p className="text-gray-400 text-sm">No processes documented yet.</p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {processes.map(p => (
                  <div key={p} className="p-4 bg-white rounded-lg border hover:shadow-md transition">
                    <h3 className="font-medium text-navy mb-3">{p}</h3>
                    <a href={`/process-map/${encodeURIComponent(p)}`}
                      className="inline-block px-3 py-1.5 text-sm bg-navy text-white rounded-lg hover:bg-navy-dark transition">
                      View Map
                    </a>
                  </div>
                ))}
              </div>
            )}
          </Tab.Panel>

          {/* Tab 6: Agent Bricks */}
          <Tab.Panel onFocus={() => fetchBricksStatus()}>
            <h2 className="text-lg font-semibold text-navy mb-4">Agent Bricks Status</h2>
            <StatusBar status={bricksStatus} />

            <div className="mt-8 grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="p-4 bg-white rounded-lg border">
                <h3 className="font-medium text-navy mb-3">Document Upload</h3>
                <p className="text-xs text-gray-500 mb-3">Upload SOPs and process docs to the UC Volume for KA indexing.</p>
                <input type="text" placeholder="/Volumes/process_intelligence/raw/documents/example.pdf"
                  className="w-full px-3 py-2 border rounded-lg text-sm mb-2" />
                <button className="px-4 py-2 bg-navy text-white text-sm rounded-lg hover:bg-navy-dark transition">
                  Upload
                </button>
              </div>

              <div className="p-4 bg-white rounded-lg border">
                <h3 className="font-medium text-navy mb-3">Run Gap Analysis</h3>
                <p className="text-xs text-gray-500 mb-3">Trigger the Supervisor Agent to analyze gaps and generate follow-ups.</p>
                <select className="w-full px-3 py-2 border rounded-lg text-sm mb-2">
                  <option value="">All Processes</option>
                  {processes.map(p => <option key={p} value={p}>{p}</option>)}
                </select>
                <button onClick={() => handleRunSupervisor()} disabled={loading}
                  className="px-4 py-2 bg-navy text-white text-sm rounded-lg hover:bg-navy-dark transition disabled:opacity-40">
                  {loading ? 'Analyzing...' : 'Analyze'}
                </button>
                {supervisorResult && (
                  <div className="mt-3 p-3 bg-gray-50 rounded text-xs">
                    <pre className="whitespace-pre-wrap">{supervisorResult.analysis}</pre>
                    <div className="mt-2 text-gray-500">
                      Gaps: {supervisorResult.gaps_found} · Conflicts: {supervisorResult.conflicts_found} · Auto-resolved: {supervisorResult.auto_resolved}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </Tab.Panel>
        </Tab.Panels>
      </Tab.Group>
    </div>
  )
}
