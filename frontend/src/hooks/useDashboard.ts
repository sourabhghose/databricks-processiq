import { useState, useCallback, useEffect } from 'react'
import axios from 'axios'
import type {
  InterviewSession,
  ProcessStep,
  GapRecord,
  CoverageData,
  FollowUpRecord,
  AgentBricksStatus,
  RiskScore,
  SmeCoverage,
  EnrichedGap,
} from '../types'

export function useDashboard() {
  const [sessions, setSessions] = useState<InterviewSession[]>([])
  const [steps, setSteps] = useState<ProcessStep[]>([])
  const [gaps, setGaps] = useState<GapRecord[]>([])
  const [coverage, setCoverage] = useState<CoverageData[]>([])
  const [followups, setFollowups] = useState<FollowUpRecord[]>([])
  const [processes, setProcesses] = useState<string[]>([])
  const [bricksStatus, setBricksStatus] = useState<AgentBricksStatus | null>(null)
  const [loading, setLoading] = useState(false)

  const fetchSessions = useCallback(async () => {
    const { data } = await axios.get('/api/interview/sessions')
    setSessions(data)
  }, [])

  const fetchSteps = useCallback(async (processName?: string, confidence?: string, needsFollowup?: boolean) => {
    const params: Record<string, string> = {}
    if (processName) params.process_name = processName
    if (confidence) params.confidence = confidence
    if (needsFollowup) params.needs_followup = 'true'
    const { data } = await axios.get('/api/dashboard/steps', { params })
    setSteps(data)
  }, [])

  const fetchGaps = useCallback(async () => {
    const { data } = await axios.get('/api/dashboard/gaps')
    setGaps(data)
  }, [])

  const fetchCoverage = useCallback(async () => {
    const { data } = await axios.get('/api/dashboard/coverage')
    setCoverage(data)
  }, [])

  const fetchFollowups = useCallback(async () => {
    const { data } = await axios.get('/api/dashboard/followups')
    setFollowups(data)
  }, [])

  const fetchProcesses = useCallback(async () => {
    const { data } = await axios.get('/api/dashboard/processes')
    setProcesses(data)
  }, [])

  const fetchBricksStatus = useCallback(async () => {
    const { data } = await axios.get('/api/dashboard/agent-bricks-status')
    setBricksStatus(data)
  }, [])

  const generateFollowups = useCallback(async () => {
    setLoading(true)
    try {
      const { data } = await axios.post('/api/dashboard/generate-followups')
      setFollowups(data)
    } finally {
      setLoading(false)
    }
  }, [])

  const runSupervisor = useCallback(async (processName?: string) => {
    setLoading(true)
    try {
      const { data } = await axios.post('/api/dashboard/run-supervisor', { process_name: processName })
      return data
    } finally {
      setLoading(false)
    }
  }, [])

  const resetSession = useCallback(async (sessionId: string) => {
    const { data } = await axios.post(`/api/interview/session/${sessionId}/reset`)
    return data
  }, [])

  const runExtraction = useCallback(async (sessionId?: string) => {
    setLoading(true)
    try {
      const { data } = await axios.post('/api/dashboard/run-extraction', sessionId ? { session_id: sessionId } : {})
      return data
    } finally {
      setLoading(false)
    }
  }, [])

  const queryGenie = useCallback(async (question: string) => {
    const { data } = await axios.post('/api/dashboard/genie-query', { question })
    return data
  }, [])

  const fetchRiskScores = useCallback(async () => {
    const { data } = await axios.get('/api/dashboard/risk-scores')
    return data as RiskScore[]
  }, [])

  const fetchSmeCoverage = useCallback(async () => {
    const { data } = await axios.get('/api/dashboard/sme-coverage')
    return data as SmeCoverage[]
  }, [])

  const fetchEnrichedGaps = useCallback(async () => {
    const { data } = await axios.get('/api/dashboard/enriched-gaps')
    return data as EnrichedGap[]
  }, [])

  const fetchTranscript = useCallback(async (sessionId: string) => {
    const { data } = await axios.get(`/api/interview/session/${sessionId}/transcript`)
    return data as { user_message: string; agent_message: string; timestamp: string }[]
  }, [])

  return {
    sessions, steps, gaps, coverage, followups, processes, bricksStatus, loading,
    fetchSessions, fetchSteps, fetchGaps, fetchCoverage, fetchFollowups,
    fetchProcesses, fetchBricksStatus, generateFollowups, runSupervisor, runExtraction, resetSession,
    queryGenie, fetchRiskScores, fetchSmeCoverage, fetchEnrichedGaps, fetchTranscript,
  }
}
