import { useState, useCallback } from 'react'
import axios from 'axios'
import type { Message } from '../types'

export function useInterview() {
  const [messages, setMessages] = useState<Message[]>([])
  const [sessionId, setSessionId] = useState<string>('')
  const [status, setStatus] = useState<'idle' | 'active' | 'complete'>('idle')
  const [isStreaming, setIsStreaming] = useState(false)
  const [retrievedSources, setRetrievedSources] = useState<string[]>([])

  const startInterview = useCallback(async (
    processName: string,
    smeName: string,
    smeEmail: string,
    smeRole: string,
    followupMode = false,
    followupContext = '',
    priorSessionId = '',
  ) => {
    const { data } = await axios.post('/api/interview/start', {
      process_name: processName,
      sme_name: smeName,
      sme_email: smeEmail,
      sme_role: smeRole,
      followup_mode: followupMode,
      followup_context: followupContext,
      prior_session_id: priorSessionId,
    })
    setSessionId(data.session_id)
    setRetrievedSources(data.retrieved_sources || [])
    setMessages([{
      role: 'assistant',
      content: data.opening_message,
      timestamp: new Date().toISOString(),
    }])
    setStatus('active')
  }, [])

  const loadSession = useCallback(async (priorSessionId: string, processName: string) => {
    try {
      const { data } = await axios.get(`/api/interview/session/${priorSessionId}`)
      if (!data || data.length === 0) return
      const loaded: Message[] = data.flatMap((turn: Record<string, string>) => {
        const msgs: Message[] = []
        if (turn.user_message && turn.user_message !== '[INTERVIEW_START]') {
          msgs.push({ role: 'user', content: turn.user_message, timestamp: turn.timestamp })
        }
        if (turn.agent_message) {
          msgs.push({ role: 'assistant', content: turn.agent_message, timestamp: turn.timestamp })
        }
        return msgs
      })
      setMessages(loaded)
      setSessionId(priorSessionId)
      setStatus('active')
    } catch (err) {
      console.error('Failed to load session:', err)
    }
  }, [])

  const sendMessage = useCallback(async (text: string, processName: string, smeEmail: string) => {
    if (!sessionId || isStreaming) return

    setMessages(prev => [...prev, {
      role: 'user',
      content: text,
      timestamp: new Date().toISOString(),
    }])

    setIsStreaming(true)
    let assistantContent = ''

    try {
      const response = await fetch('/api/interview/message', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: sessionId,
          message: text,
          process_name: processName,
          sme_email: smeEmail,
        }),
      })

      const reader = response.body?.getReader()
      const decoder = new TextDecoder()

      if (!reader) return

      setMessages(prev => [...prev, {
        role: 'assistant',
        content: '',
        timestamp: new Date().toISOString(),
      }])

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        const chunk = decoder.decode(value, { stream: true })
        const lines = chunk.split('\n')

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          const content = line.slice(6)

          if (content === '[DONE]') continue
          if (content === '[INTERVIEW_COMPLETE]') {
            setStatus('complete')
            continue
          }

          assistantContent += content
          setMessages(prev => {
            const updated = [...prev]
            updated[updated.length - 1] = {
              ...updated[updated.length - 1],
              content: assistantContent,
            }
            return updated
          })
        }
      }
    } catch (err) {
      console.error('Stream error:', err)
    } finally {
      setIsStreaming(false)
    }
  }, [sessionId, isStreaming])

  return { messages, sessionId, status, isStreaming, retrievedSources, startInterview, sendMessage, loadSession }
}
