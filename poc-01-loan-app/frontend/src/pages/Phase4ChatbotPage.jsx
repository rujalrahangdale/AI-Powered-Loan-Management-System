import { useState, useRef, useEffect } from 'react'
import { buildAuthHeaders } from '../services/api'

const SUGGESTIONS = [
  { label: 'Pending list', text: 'list all the pending application' },
  { label: 'Dashboard', text: 'get the dashboard summary' },
  { label: 'App details', text: 'get details of application 1' },
  { label: 'Approve app', text: 'approve application 26' },
  { label: 'Reject app', text: 'reject application 24' },
  { label: 'Update status', text: 'update the application 25 status to approved' },
]

export default function Phase4ChatbotPage() {
  const [messages, setMessages] = useState([{
    id: 0, role: 'assistant',
    content: 'Hello! I am your MCP Loan Agent. I can list applications, get details, update status, and more. Try: "approve application 26" or "list pending applications".',
    toolCalls: [],
  }])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [sessionId] = useState(() => Math.random().toString(36).slice(2, 10))
  const endRef = useRef(null)

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages])

  const handleSend = async (e) => {
    e?.preventDefault()
    const text = input.trim()
    if (!text) return
    const userMsg = { id: Date.now(), role: 'user', content: text }
    setMessages(prev => [...prev, userMsg])
    setInput('')
    setLoading(true)
    try {
      const res = await fetch('/api/v1/mcp/chat', {
        method: 'POST',
        headers: buildAuthHeaders(),
        body: JSON.stringify({ message: text, session_id: sessionId }),
      })
      const data = await res.json()
      setMessages(prev => [...prev, {
        id: Date.now() + 1,
        role: 'assistant',
        content: data.output || 'No response.',
        toolCalls: data.tool_calls || [],
      }])
    } catch {
      setMessages(prev => [...prev, { id: Date.now() + 1, role: 'assistant', content: 'Error: could not reach MCP service.', toolCalls: [] }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 60px)', background: '#f5f0ff' }}>
      {/* Header */}
      <div style={{ padding: '0.75rem 1.5rem', background: '#1a237e', color: '#fff', flexShrink: 0 }}>
        <strong>Phase 4 — MCP Chat</strong>
        <span style={{ marginLeft: '1rem', color: 'rgba(255,255,255,0.75)', fontSize: '0.85rem' }}>
          Industry-standard MCP protocol · transparent tool calls · auditable AI actions
        </span>
      </div>

      {/* Messages */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '1rem 1.5rem', minHeight: 0 }}>
        {messages.map(msg => (
          <div key={msg.id} style={{ display: 'flex', flexDirection: 'column', alignItems: msg.role === 'user' ? 'flex-end' : 'flex-start', marginBottom: '1rem' }}>
            <div style={{
              maxWidth: '75%', padding: '0.75rem 1rem', borderRadius: 10,
              background: msg.role === 'user' ? '#1a237e' : '#fff',
              color: msg.role === 'user' ? '#fff' : '#1a1a2e',
              boxShadow: '0 1px 4px rgba(0,0,0,0.1)',
              whiteSpace: 'pre-wrap', fontSize: '0.95rem', lineHeight: 1.5,
            }}>
              {msg.role === 'assistant' && <div style={{ fontSize: '1.1rem', marginBottom: 4 }}>🤖</div>}
              {msg.content}
              {msg.toolCalls && msg.toolCalls.length > 0 && (
                <details style={{ marginTop: 8 }}>
                  <summary style={{ fontSize: '0.78rem', color: '#5c35b0', cursor: 'pointer', fontWeight: 600 }}>
                    🔧 Tool Calls ({msg.toolCalls.length})
                  </summary>
                  {msg.toolCalls.map((tc, i) => (
                    <div key={i} style={{ fontSize: '0.78rem', color: '#555', marginTop: 4, padding: '4px 8px', background: '#f0ebff', borderRadius: 4 }}>
                      {tc.tool} — {JSON.stringify(tc.args || {})}
                    </div>
                  ))}
                </details>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div style={{ color: '#5c35b0', fontSize: '0.9rem', padding: '0.5rem 0' }}>🤖 MCP Agent is working...</div>
        )}
        <div ref={endRef} />
      </div>

      {/* Input */}
      <form onSubmit={handleSend} style={{ display: 'flex', gap: 8, padding: '0.75rem 1.5rem', background: '#fff', borderTop: '1px solid #e0d5f5', flexShrink: 0 }}>
        <input value={input} onChange={e => setInput(e.target.value)} disabled={loading}
          placeholder="Ask about dashboard, applications, status, or documents..."
          style={{ flex: 1, padding: '0.6rem 1rem', borderRadius: 8, border: '1px solid #ccc', fontSize: '0.95rem' }} />
        <button type="submit" disabled={loading || !input.trim()}
          style={{ padding: '0.6rem 1.5rem', background: '#1a237e', color: '#fff', border: 'none', borderRadius: 8, fontWeight: 600, cursor: 'pointer' }}>
          Send
        </button>
      </form>

      {/* Suggestions */}
      <div style={{ padding: '0.5rem 1.5rem 0.75rem', background: '#fff', borderTop: '1px solid #f0ebff', flexShrink: 0 }}>
        <div style={{ fontSize: '0.78rem', color: '#888', marginBottom: 5 }}>Quick actions:</div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
          {SUGGESTIONS.map(s => (
            <button key={s.label} type="button" onClick={() => setInput(s.text)}
              style={{ padding: '0.28rem 0.75rem', background: '#f0ebff', border: '1px solid #c9b8f0', borderRadius: 20, fontSize: '0.78rem', cursor: 'pointer', color: '#3d2b9e' }}>
              {s.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}

