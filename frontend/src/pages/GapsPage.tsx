import { useEffect } from 'react'
import { useDashboard } from '../hooks/useDashboard'
import GapReport from '../components/GapReport'

export default function GapsPage() {
  const { gaps, followups, fetchGaps, fetchFollowups, generateFollowups, loading } = useDashboard()

  useEffect(() => {
    fetchGaps()
    fetchFollowups()
  }, [])

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-text-primary">Gap Report</h1>
        <p className="text-text-muted text-sm mt-1">Identify and address knowledge gaps in documented processes</p>
      </div>
      <GapReport gaps={gaps} followups={followups} onGenerateFollowups={generateFollowups} loading={loading} />
    </div>
  )
}
