import { useState, useRef, useEffect } from 'react'
import { API_BASE, buildAuthHeaders } from '../services/api'

const AGENT_SUGGESTIONS = [
  { label: 'Application status', text: 'What is the status of application 1?' },
  { label: 'Applicant details', text: 'What is the credit score of applicant 1?' },
  { label: 'Pending list', text: 'How many applications are under review?' },
  { label: 'Dashboard', text: 'Give me the full dashboard summary' },
  { label: 'Policy question', text: 'What documents are required for a home loan?' },
  { label: 'Multi-tool', text: 'Get status of application 1 and home loan policy' },
]

function AgentStep({ step, index }) {
  return (
    <div style={{
      border: '1px solid #e0d5f5',
      borderRadius: 8,
      padding: '0.75rem 1rem',
      marginBottom: '0.5rem',
      background: '#faf8ff',
    }}>
      <div style={{ fontWeight: 600, color: '#5c35b0', fontSize: '0.85rem', marginBottom: 4 }}>
        ⚙️ Step {index + 1} — {step.tool}
      </div>
      <div style={{ fontSize: '0.8rem', color: '#555', marginBottom: 4 }}>
        <strong>Args:</strong> {JSON.stringify(step.args || {})}
      </div>
    </div>
  )
}

function AgentMessage({ msg }) {
  const isBot = msg.sender === 'bot'
  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      alignItems: isBot ? 'flex-start' : 'flex-end',
      marginBottom: '1rem',
    }}>
      <div style={{
        maxWidth: '75%',
        background: isBot ? '#f0ebff' : '#1a237e',
        color: isBot ? '#1a1a2e' : '#fff',
        borderRadius: isBot ? '0 12px 12px 12px' : '12px 0 12px 12px',
        padding: '0.75rem 1rem',
        fontSize: '0.95rem',
        lineHeight: 1.5,
      }}>
        {isBot && <div style={{ fontSize: '1.2rem', marginBottom: 4 }}>🤖</div>}
        <div style={{ whiteSpace: 'pre-wrap' }}>{msg.text || '...'}</div>

        {msg.toolCalls && msg.toolCalls.length > 0 && (
          <div style={{ marginTop: '0.75rem' }}>
            <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#5c35b0', marginBottom: 6 }}>
              🔧 Agent Tool Calls ({msg.toolCalls.length})
            </div>
            {msg.toolCalls.map((call, i) => (
              <AgentStep key={i} step={call} index={i} />
            ))}
          </div>
        )}

        {msg.metadata && (
          <div style={{
            marginTop: '0.5rem',
            padding: '0.5rem',
            background: '#ede9f7',
            borderRadius: 6,
            fontSize: '0.78rem',
            color: '#444',
          }}>
            <strong>Trace:</strong>{' '}
            Planned: [{(msg.metadata.planned_tools || []).join(', ') || 'none'}] →{' '}
            Executed: [{(msg.metadata.executed_tools || []).join(', ') || 'none'}]
          </div>
        )}
      </div>
    </div>
  )
}

export default function AgentPage() {
  const [messages, setMessages] = useState([{
    id: 0,
    sender: 'bot',
    text: "Hello! I am your Loan Application Agent.\n\nI plan tool calls, execute them against live data, and show you exactly what I did. Ask me about applications, applicants, policy, or dashboard.",
    toolCalls: [],
    metadata: null,
  }])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [planningTools, setPlanningTools] = useState([])
  const endRef = useRef(null)

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages, planningTools])

  const parseSSE = (buffer, onEvent) => {
    const events = buffer.split(/\r?\n\r?\n/)
    const remainder = events.pop() || ''
    let done = false
    for (const block of events) {
      for (const line of block.split(/\r?\n/).map(l => l.trim()).filter(l => l.startsWith('data: '))) {
        const payload = JSON.parse(line.slice(6))
        if (onEvent(payload) === 'done') done = true
      }
    }
    return { remainder, done }
  }

  const appendText = (id, chunk) => setMessages(prev => prev.map(m => m.id === id ? { ...m, text: m.text + chunk } : m))
  const setMeta = (id, metadata) => setMessages(prev => prev.map(m => m.id === id ? { ...m, metadata } : m))
  const setSources = (id, sources) => setMessages(prev => prev.map(m => m.id === id ? { ...m, sources } : m))
  const setToolCallsOnMsg = (id, toolCalls) => setMessages(prev => prev.map(m => m.id === id ? { ...m, toolCalls } : m))
  const replaceMsg = (id, text, toolCalls, metadata) => setMessages(prev => prev.map(m => m.id === id ? { ...m, text, toolCalls, metadata } : m))

  const handleSend = async (e) => {
    e?.preventDefault()
    const question = input.trim()
    if (!question) return
    const seed = Date.now()
    const botId = seed + 1
    setMessages(prev => [...prev,
      { id: seed, sender: 'user', text: question },
      { id: botId, sender: 'bot', text: '', toolCalls: [], metadata: null, sources: [] },
    ])
    setInput('')
    setLoading(true)
    setPlanningTools([])

    try {
      const response = await fetch(`${API_BASE}/agent/stream`, {
        method: 'POST',
        headers: buildAuthHeaders(),
        body: JSON.stringify({ question }),
      })
      if (!response.ok || !response.body) throw new Error('Stream unavailable')
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      let finished = false
      while (!finished) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const parsed = parseSSE(buffer, (payload) => {
          if (payload.type === 'chunk') appendText(botId, payload.content)
          if (payload.type === 'tool_calls') { setPlanningTools(payload.tool_calls || []); setToolCallsOnMsg(botId, payload.tool_calls || []) }
          if (payload.type === 'metadata') { setMeta(botId, payload.metadata); setPlanningTools([]) }
          if (payload.type === 'sources') setSources(botId, payload.sources || [])
          if (payload.type === 'error') throw new Error(payload.message)
          if (payload.type === 'done') return 'done'
        })
        buffer = parsed.remainder
        finished = parsed.done
      }
      await reader.cancel().catch(() => {})
    } catch {
      try {
        const res = await fetch(`${API_BASE}/agent/query`, {
          method: 'POST',
          headers: buildAuthHeaders(),
          body: JSON.stringify({ question }),
        })
        const data = await res.json()
        replaceMsg(botId, data.answer || 'No answer.', data.tool_calls || [], data.metadata || null)
      } catch {
        replaceMsg(botId, 'Sorry, agent is unavailable right now.', [], null)
      }
    } finally {
      setLoading(false)
      setPlanningTools([])
    }
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 60px)', background: '#f5f0ff' }}>
      {/* Header */}
      <div style={{ padding: '1rem 1.5rem', background: 'linear-gradient(135deg,#1a237e,#5c35b0)', color: '#fff' }}>
        <h2 style={{ margin: 0, fontSize: '1.3rem' }}>🧠 Phase 3 — Loan Agent</h2>
        <p style={{ margin: '0.25rem 0 0', fontSize: '0.85rem', opacity: 0.85 }}>
          Plans tool calls · Executes against live data · Shows full trace
        </p>
      </div>

      {/* Planning banner */}
      {planningTools.length > 0 && (
        <div style={{ background: '#fff3cd', padding: '0.5rem 1.5rem', fontSize: '0.85rem', color: '#856404' }}>
          ⚡ Planning: {planningTools.map(t => t.tool).join(' → ')}
        </div>
      )}

      {/* Messages */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '1rem 1.5rem' }}>
        {messages.map(msg => <AgentMessage key={msg.id} msg={msg} />)}
        {loading && !planningTools.length && (
          <div style={{ color: '#5c35b0', fontSize: '0.9rem', padding: '0.5rem 0' }}>
            🤖 Agent is working...
          </div>
        )}
        <div ref={endRef} />
      </div>

      {/* Input */}
      <form onSubmit={handleSend} style={{ display: 'flex', gap: 8, padding: '1rem 1.5rem', background: '#fff', borderTop: '1px solid #e0d5f5' }}>
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          placeholder="Ask about applications, applicants, policy or dashboard..."
          disabled={loading}
          style={{ flex: 1, padding: '0.6rem 1rem', borderRadius: 8, border: '1px solid #ccc', fontSize: '0.95rem' }}
        />
        <button type="submit" disabled={loading || !input.trim()}
          style={{ padding: '0.6rem 1.5rem', background: '#1a237e', color: '#fff', border: 'none', borderRadius: 8, fontWeight: 600, cursor: loading ? 'not-allowed' : 'pointer' }}>
          {loading ? 'Running...' : 'Ask Agent'}
        </button>
      </form>

      {/* Suggestions */}
      <div style={{ padding: '0.75rem 1.5rem 1rem', background: '#fff', borderTop: '1px solid #f0ebff' }}>
        <div style={{ fontSize: '0.8rem', color: '#666', marginBottom: 6 }}>Try:</div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
          {AGENT_SUGGESTIONS.map(s => (
            <button key={s.label} type="button"
              onClick={() => setInput(s.text)}
              style={{ padding: '0.3rem 0.75rem', background: '#f0ebff', border: '1px solid #c9b8f0', borderRadius: 20, fontSize: '0.8rem', cursor: 'pointer', color: '#3d2b9e' }}>
              {s.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
