import { useState, useRef, useEffect, useCallback } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useInterview } from '../hooks/useInterview'
import ChatWindow from '../components/ChatWindow'
import TypingIndicator from '../components/TypingIndicator'

export default function InterviewPage() {
  const [searchParams] = useSearchParams()
  const { messages, sessionId, status, isStreaming, retrievedSources, startInterview, sendMessage, loadSession } = useInterview()

  const [processName, setProcessName] = useState(searchParams.get('process') || '')
  const [smeName, setSmeName] = useState('')
  const [smeEmail, setSmeEmail] = useState('')
  const [smeRole, setSmeRole] = useState(searchParams.get('role') || '')
  const [inputText, setInputText] = useState('')
  const [resumeToast, setResumeToast] = useState<string | null>(null)
  const [isListening, setIsListening] = useState(false)
  const [voiceSupported] = useState(() => 'SpeechRecognition' in window || 'webkitSpeechRecognition' in window)
  const [ttsEnabled, setTtsEnabled] = useState(true)
  const [isSpeaking, setIsSpeaking] = useState(false)
  const recognitionRef = useRef<any>(null)

  const speak = useCallback((text: string) => {
    if (!ttsEnabled || !window.speechSynthesis) return
    window.speechSynthesis.cancel()
    // Strip markdown formatting
    const clean = text
      .replace(/\[INTERVIEW_COMPLETE\]/g, '')
      .replace(/#{1,6}\s/g, '')
      .replace(/\*\*(.+?)\*\*/g, '$1')
      .replace(/\*(.+?)\*/g, '$1')
      .replace(/`(.+?)`/g, '$1')
      .replace(/---/g, '')
      .replace(/\n{2,}/g, '. ')
      .replace(/\n/g, ' ')
      .trim()
    if (!clean) return
    const utterance = new SpeechSynthesisUtterance(clean)
    utterance.lang = 'en-AU'
    utterance.rate = 1.0
    utterance.pitch = 1.0
    // Prefer a natural-sounding voice if available
    const voices = window.speechSynthesis.getVoices()
    const preferred = voices.find(v => v.lang.startsWith('en') && v.localService) || voices.find(v => v.lang.startsWith('en'))
    if (preferred) utterance.voice = preferred
    utterance.onstart = () => setIsSpeaking(true)
    utterance.onend = () => setIsSpeaking(false)
    utterance.onerror = () => setIsSpeaking(false)
    window.speechSynthesis.speak(utterance)
  }, [ttsEnabled])

  // Speak new assistant messages when streaming completes
  const prevStreamingRef = useRef(false)
  useEffect(() => {
    if (prevStreamingRef.current && !isStreaming && messages.length > 0) {
      const last = messages[messages.length - 1]
      if (last.role === 'assistant') speak(last.content)
    }
    prevStreamingRef.current = isStreaming
  }, [isStreaming, messages, speak])
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const chatEndRef = useRef<HTMLDivElement>(null)

  const toggleVoice = useCallback(() => {
    if (!voiceSupported) return

    if (isListening) {
      recognitionRef.current?.stop()
      setIsListening(false)
      return
    }

    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
    const recognition = new SpeechRecognition()
    recognition.continuous = true
    recognition.interimResults = true
    recognition.lang = 'en-AU'

    let finalTranscript = ''

    recognition.onresult = (event: any) => {
      let interim = ''
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const transcript = event.results[i][0].transcript
        if (event.results[i].isFinal) {
          finalTranscript += transcript + ' '
        } else {
          interim = transcript
        }
      }
      setInputText(finalTranscript + interim)
    }

    recognition.onerror = () => { setIsListening(false) }
    recognition.onend = () => { setIsListening(false) }

    recognitionRef.current = recognition
    recognition.start()
    setIsListening(true)
  }, [isListening, voiceSupported])

  const isFollowup = searchParams.get('followup') === 'true'
  const followupContext = searchParams.get('context') || ''
  const priorSession = searchParams.get('prior_session') || ''

  // Auto-load prior session if provided in URL
  useEffect(() => {
    if (priorSession && status === 'idle') {
      loadSession(priorSession, processName)
    }
  }, [priorSession])

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleStart = async () => {
    if (!processName || !smeName || !smeEmail) return
    await startInterview(processName, smeName, smeEmail, smeRole, isFollowup, followupContext, priorSession)
  }

  const handleSend = async () => {
    if (!inputText.trim() || isStreaming) return
    const text = inputText.trim()
    setInputText('')
    await sendMessage(text, processName, smeEmail)
    inputRef.current?.focus()
  }

  const handleSaveAndResume = useCallback(() => {
    if (!sessionId) return
    const resumeUrl = `${window.location.origin}/interview?process=${encodeURIComponent(processName)}&prior_session=${sessionId}`
    navigator.clipboard?.writeText(resumeUrl).catch(() => {})
    setResumeToast(resumeUrl)
  }, [sessionId, processName])

  const scrollToTop = () => window.scrollTo({ top: 0, behavior: 'smooth' })
  const scrollToBottom = () => chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })

  if (status === 'idle') {
    return (
      <div className="min-h-screen flex items-center justify-center p-4">
        <div className="max-w-lg w-full p-8 bg-surface rounded-2xl border border-border shadow-2xl shadow-black/20">
          <div className="mb-6">
            <h1 className="text-2xl font-bold text-text-primary mb-1">Start Interview</h1>
            {isFollowup && (
              <div className="mt-3 p-3 bg-warning/10 border border-warning/20 rounded-lg text-sm text-warning">
                <strong>Follow-up interview</strong>: {followupContext}
              </div>
            )}
            <p className="text-text-muted text-sm">Capture process knowledge from a subject matter expert</p>
          </div>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1.5">Process Name</label>
              <input type="text" value={processName} onChange={e => setProcessName(e.target.value)}
                placeholder="e.g. Meter Connection"
                className="w-full px-3.5 py-2.5 bg-background border border-border rounded-lg text-text-primary placeholder-text-muted focus:ring-2 focus:ring-primary/50 focus:border-primary focus:outline-none transition" />
            </div>
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1.5">Your Name</label>
              <input type="text" value={smeName} onChange={e => setSmeName(e.target.value)}
                placeholder="e.g. Jane Smith"
                className="w-full px-3.5 py-2.5 bg-background border border-border rounded-lg text-text-primary placeholder-text-muted focus:ring-2 focus:ring-primary/50 focus:border-primary focus:outline-none transition" />
            </div>
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1.5">Email</label>
              <input type="email" value={smeEmail} onChange={e => setSmeEmail(e.target.value)}
                placeholder="e.g. jane.smith@ausnet.com.au"
                className="w-full px-3.5 py-2.5 bg-background border border-border rounded-lg text-text-primary placeholder-text-muted focus:ring-2 focus:ring-primary/50 focus:border-primary focus:outline-none transition" />
            </div>
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1.5">Role</label>
              <input type="text" value={smeRole} onChange={e => setSmeRole(e.target.value)}
                placeholder="e.g. Field Operations Manager"
                className="w-full px-3.5 py-2.5 bg-background border border-border rounded-lg text-text-primary placeholder-text-muted focus:ring-2 focus:ring-primary/50 focus:border-primary focus:outline-none transition" />
            </div>
            <button onClick={handleStart} disabled={!processName || !smeName || !smeEmail}
              className="w-full py-3 bg-primary text-white rounded-lg font-semibold hover:bg-primary-hover transition disabled:opacity-40 disabled:cursor-not-allowed mt-2">
              Start Interview
            </button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-3xl mx-auto pt-6 pb-32">
      {/* Status banner */}
      <div className="mx-4 px-4 py-3 bg-surface rounded-xl border border-border mb-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-text-primary">{processName}</h2>
            <p className="text-xs text-text-muted mt-0.5">{smeEmail || 'Interview session'}</p>
          </div>
          {status === 'active' && (
            <div className="flex items-center gap-3">
              {isSpeaking && (
                <div className="flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-primary animate-bounce" style={{ animationDelay: '0ms' }} />
                  <span className="w-1.5 h-1.5 rounded-full bg-primary animate-bounce" style={{ animationDelay: '150ms' }} />
                  <span className="w-1.5 h-1.5 rounded-full bg-primary animate-bounce" style={{ animationDelay: '300ms' }} />
                </div>
              )}
              <button
                onClick={() => { setTtsEnabled(e => !e); window.speechSynthesis?.cancel(); setIsSpeaking(false) }}
                title={ttsEnabled ? 'Mute voice' : 'Unmute voice'}
                className={`w-7 h-7 rounded-full flex items-center justify-center transition ${ttsEnabled ? 'bg-primary/10 text-primary hover:bg-primary/20' : 'bg-surface-elevated text-text-muted hover:text-text-secondary'}`}>
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  {ttsEnabled
                    ? <><path strokeLinecap="round" strokeLinejoin="round" d="M15.536 8.464a5 5 0 010 7.072M12 6v12m0 0l-4-4m4 4l4-4" /><path strokeLinecap="round" strokeLinejoin="round" d="M11 5L6 9H2v6h4l5 4V5z" /></>
                    : <><path strokeLinecap="round" strokeLinejoin="round" d="M11 5L6 9H2v6h4l5 4V5z" /><line x1="23" y1="9" x2="17" y2="15" /><line x1="17" y1="9" x2="23" y2="15" /></>
                  }
                </svg>
              </button>
              <span className="w-2 h-2 rounded-full bg-success animate-pulse" />
              <span className="text-xs text-success font-medium">Live</span>
            </div>
          )}
        </div>
        {retrievedSources.length > 0 && (
          <div className="mt-2 px-3 py-1.5 bg-primary/10 border border-primary/20 rounded-lg text-xs text-primary">
            Context loaded from {retrievedSources.length} document(s)
          </div>
        )}
      </div>

      {status === 'complete' && (
        <div className="mx-4 mt-2 p-3 bg-success/10 border border-success/20 rounded-lg text-success font-medium text-sm">
          Interview complete. Thank you for your time, {smeName}.
        </div>
      )}

      <ChatWindow messages={messages} isStreaming={isStreaming} />
      {isStreaming && <div className="px-4"><TypingIndicator /></div>}
      <div ref={chatEndRef} />

      {/* Resume-later toast */}
      {resumeToast && (
        <div className="fixed top-4 left-1/2 -translate-x-1/2 z-50 bg-surface border border-primary/30 text-text-primary px-5 py-4 rounded-xl shadow-2xl shadow-black/40 max-w-sm w-full mx-4">
          <p className="text-sm font-medium mb-1.5">Session saved! Resume URL copied to clipboard:</p>
          <p className="text-xs break-all text-text-muted mb-2">{resumeToast}</p>
          <button onClick={() => setResumeToast(null)} className="text-xs text-primary hover:text-primary-hover transition">Dismiss</button>
        </div>
      )}

      {/* Scroll arrows */}
      <div className="fixed right-6 bottom-28 flex flex-col gap-2 z-40">
        <button onClick={scrollToTop}
          className="w-9 h-9 bg-surface border border-border rounded-full shadow-lg shadow-black/20 flex items-center justify-center hover:bg-surface-elevated transition"
          title="Scroll to top">
          <svg className="w-4 h-4 text-text-secondary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
          </svg>
        </button>
        <button onClick={scrollToBottom}
          className="w-9 h-9 bg-surface border border-border rounded-full shadow-lg shadow-black/20 flex items-center justify-center hover:bg-surface-elevated transition"
          title="Scroll to bottom">
          <svg className="w-4 h-4 text-text-secondary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </button>
      </div>

      {status === 'active' && (
        <div className="fixed bottom-0 left-60 right-0 bg-background/80 backdrop-blur-xl border-t border-border p-4">
          <div className="max-w-3xl mx-auto space-y-2">
            <div className="flex gap-3">
              <div className="flex-1 relative">
                <textarea ref={inputRef} value={inputText} onChange={e => setInputText(e.target.value)}
                  onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend() } }}
                  placeholder={isListening ? 'Listening...' : 'Type or speak your response...'}
                  rows={2} disabled={isStreaming}
                  className={`w-full px-4 py-3 pr-12 bg-surface border rounded-xl resize-none text-text-primary placeholder-text-muted focus:ring-2 focus:ring-primary/50 focus:border-primary focus:outline-none disabled:opacity-50 transition ${isListening ? 'border-danger/60 ring-2 ring-danger/30' : 'border-border'}`} />
                {voiceSupported && (
                  <button
                    onClick={toggleVoice}
                    disabled={isStreaming}
                    title={isListening ? 'Stop recording' : 'Start voice input'}
                    className={`absolute right-3 bottom-3 w-7 h-7 rounded-full flex items-center justify-center transition ${isListening ? 'bg-danger text-white animate-pulse' : 'bg-surface-elevated text-text-secondary hover:text-danger hover:bg-danger/10'}`}>
                    <svg className="w-4 h-4" fill={isListening ? 'currentColor' : 'none'} viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
                      <path strokeLinecap="round" strokeLinejoin="round" d="M19 10v2a7 7 0 0 1-14 0v-2M12 19v4M8 23h8" />
                    </svg>
                  </button>
                )}
              </div>
              <button onClick={handleSend} disabled={isStreaming || !inputText.trim()}
                className="px-6 py-3 bg-primary text-white rounded-xl font-medium hover:bg-primary-hover transition disabled:opacity-40 self-end">
                Send
              </button>
            </div>
            <div className="flex justify-end">
              <button onClick={handleSaveAndResume}
                className="text-xs text-text-muted hover:text-primary transition">
                Save &amp; Resume Later
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
