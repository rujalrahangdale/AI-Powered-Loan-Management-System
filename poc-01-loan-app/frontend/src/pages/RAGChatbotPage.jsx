import { useState, useRef, useEffect } from 'react'
import api, { API_BASE, buildAuthHeaders } from '../services/api'
import '../styles/chatbot.css'

function parseServerSentEvents(buffer, onEvent) {
  const events = buffer.split(/\r?\n\r?\n/)
  const remainder = events.pop() || ''
  let sawDone = false

  for (const eventText of events) {
    const dataLines = eventText
      .split(/\r?\n/)
      .map((line) => line.trim())
      .filter((line) => line.startsWith('data: '))

    for (const line of dataLines) {
      const payload = JSON.parse(line.slice(6))
      if (onEvent(payload) === 'done') {
        sawDone = true
      }
    }
  }

  return { remainder, sawDone }
}

const ASSISTANT_WELCOME = 'Hello! I\'m your Loan Assistant. Ask policy questions, or ask about applications, applicants, statuses, and dashboards. I\'ll choose the right source automatically.'

const AGENT_INTENT = /application|applicant|dashboard|status|under review|approved|rejected|credit score|how many|list all|count/i

function shouldUseAgent(question) {
  return AGENT_INTENT.test(question)
}

const STATUS_BADGE = { submitted: '#1565c0', not_eligible: '#424242', under_review: '#e65100', approved: '#2e7d32', rejected: '#b71c1c', disbursed: '#4a148c' }

function DashboardWidget({ data }) {
  const stats = [
    { label: 'Total Applications', value: data.total_applications, color: '#1a237e' },
    { label: 'Total Amount', value: `₹${Number(data.total_amount_requested).toLocaleString('en-IN')}`, color: '#4a148c' },
    { label: 'Under Review', value: data.by_status?.under_review ?? 0, color: '#e65100' },
    { label: 'Approved', value: data.by_status?.approved ?? 0, color: '#2e7d32' },
  ]
  return (
    <div style={{ marginTop: 10 }}>
      <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#555', marginBottom: 6 }}>📊 Dashboard Summary</div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2,1fr)', gap: 8 }}>
        {stats.map(s => (
          <div key={s.label} style={{ background: '#fff', border: `2px solid ${s.color}20`, borderRadius: 8, padding: '0.5rem 0.75rem' }}>
            <div style={{ fontSize: '1.2rem', fontWeight: 700, color: s.color }}>{s.value}</div>
            <div style={{ fontSize: '0.72rem', color: '#666' }}>{s.label}</div>
          </div>
        ))}
      </div>
      {data.by_status && (
        <div style={{ marginTop: 8, display: 'flex', flexWrap: 'wrap', gap: 6 }}>
          {Object.entries(data.by_status).map(([k, v]) => (
            <span key={k} style={{ background: (STATUS_BADGE[k] || '#555') + '18', color: STATUS_BADGE[k] || '#555', borderRadius: 12, padding: '2px 10px', fontSize: '0.75rem', fontWeight: 600 }}>
              {k}: {v}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}

function ApplicationsWidget({ data, args }) {
  const items = data?.items || []
  const total = data?.total_count ?? items.length
  return (
    <div style={{ marginTop: 10 }}>
      <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#555', marginBottom: 6 }}>
        📋 Applications {args?.status ? `(${args.status})` : ''} — {total} found
      </div>
      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.78rem' }}>
          <thead>
            <tr style={{ background: '#f0ebff' }}>
              {['ID', 'Type', 'Amount', 'Status', 'Submitted'].map(h => (
                <th key={h} style={{ padding: '6px 8px', textAlign: 'left', color: '#3d2b9e', fontWeight: 700 }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {items.map((app, i) => (
              <tr key={app.id} style={{ background: i % 2 === 0 ? '#faf8ff' : '#fff' }}>
                <td style={{ padding: '5px 8px' }}>#{app.id}</td>
                <td style={{ padding: '5px 8px', textTransform: 'capitalize' }}>{app.loan_type}</td>
                <td style={{ padding: '5px 8px' }}>₹{Number(app.amount_requested).toLocaleString('en-IN')}</td>
                <td style={{ padding: '5px 8px' }}>
                  <span style={{ background: (STATUS_BADGE[app.status] || '#555') + '18', color: STATUS_BADGE[app.status] || '#555', borderRadius: 10, padding: '2px 8px', fontWeight: 600 }}>
                    {app.status?.replace('_', ' ')}
                  </span>
                </td>
                <td style={{ padding: '5px 8px' }}>{app.submitted_at ? new Date(app.submitted_at).toLocaleDateString('en-IN') : '-'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function ApplicationDetailWidget({ data }) {
  if (!data) return null
  return (
    <div style={{ marginTop: 10, background: '#fff', border: '1px solid #e0d5f5', borderRadius: 8, padding: '0.75rem' }}>
      <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#555', marginBottom: 6 }}>🗂 Application #{data.id}</div>
      {[
        ['Loan Type', data.loan_type],
        ['Amount', `₹${Number(data.amount_requested).toLocaleString('en-IN')}`],
        ['Tenure', `${data.tenure_months} months`],
        ['Status', data.status?.replace('_', ' ')],
        ['Purpose', data.purpose],
        ['Submitted', data.submitted_at ? new Date(data.submitted_at).toLocaleDateString('en-IN') : '-'],
      ].map(([k, v]) => (
        <div key={k} style={{ display: 'flex', gap: 8, marginBottom: 3, fontSize: '0.8rem' }}>
          <span style={{ color: '#888', minWidth: 80 }}>{k}</span>
          <span style={{ fontWeight: 600, color: k === 'Status' ? (STATUS_BADGE[data.status] || '#333') : '#222' }}>{v}</span>
        </div>
      ))}
    </div>
  )
}

function ApplicantWidget({ data }) {
  if (!data) return null
  return (
    <div style={{ marginTop: 10, background: '#fff', border: '1px solid #e0d5f5', borderRadius: 8, padding: '0.75rem' }}>
      <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#555', marginBottom: 6 }}>👤 Applicant — {data.name}</div>
      {[
        ['Email', data.email],
        ['Phone', data.phone],
        ['Employment', data.employment_status],
        ['Income', `₹${Number(data.annual_income).toLocaleString('en-IN')}`],
        ['Credit Score', data.credit_score ?? 'N/A'],
      ].map(([k, v]) => (
        <div key={k} style={{ display: 'flex', gap: 8, marginBottom: 3, fontSize: '0.8rem' }}>
          <span style={{ color: '#888', minWidth: 100 }}>{k}</span>
          <span style={{ fontWeight: 600, color: '#222' }}>{v}</span>
        </div>
      ))}
    </div>
  )
}

function AgentWidgets({ widgets }) {
  if (!widgets || widgets.length === 0) return null
  return (
    <div style={{ marginTop: 10 }}>
      {widgets.map((w, i) => {
        if (w.tool === 'get_dashboard_summary') return <DashboardWidget key={i} data={w.data} />
        if (w.tool === 'list_applications') return <ApplicationsWidget key={i} data={w.data} args={w.args} />
        if (w.tool === 'get_application_details') return <ApplicationDetailWidget key={i} data={w.data} />
        if (w.tool === 'get_applicant_details') return <ApplicantWidget key={i} data={w.data} />
        return null
      })}
    </div>
  )
}

export default function RAGChatbotPage({ enableAgent = true }) {
  const [messages, setMessages] = useState([
    { id: 1, text: ASSISTANT_WELCOME, sender: 'bot' }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const messagesEndRef = useRef(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const appendBotText = (messageId, chunk) => {
    setMessages((prev) => prev.map((message) => (
      message.id === messageId
        ? { ...message, text: `${message.text}${chunk}` }
        : message
    )))
  }

  const updateBotSources = (messageId, sources) => {
    setMessages((prev) => prev.map((message) => (
      message.id === messageId
        ? { ...message, sources }
        : message
    )))
  }

  const updateBotToolCalls = (messageId, toolCalls) => {
    setMessages((prev) => prev.map((message) => (
      message.id === messageId
        ? { ...message, toolCalls }
        : message
    )))
  }

  const updateBotMetadata = (messageId, metadata) => {
    setMessages((prev) => prev.map((message) => (
      message.id === messageId
        ? { ...message, metadata }
        : message
    )))
  }

  const replaceBotMessage = (messageId, text, sources = [], toolCalls = [], metadata = null) => {
    setMessages((prev) => prev.map((message) => (
      message.id === messageId
        ? { ...message, text, sources, toolCalls, metadata }
        : message
    )))
  }

  const applyStreamPayload = (payload, botMessageId) => {
    if (payload.type === 'chunk') {
      appendBotText(botMessageId, payload.content)
    }

    if (payload.type === 'sources') {
      updateBotSources(botMessageId, payload.sources || [])
    }

    if (payload.type === 'tool_calls') {
      updateBotToolCalls(botMessageId, payload.tool_calls || [])
    }

    if (payload.type === 'metadata') {
      updateBotMetadata(botMessageId, payload.metadata || null)
    }

    if (payload.type === 'error') {
      throw new Error(payload.message)
    }

    if (payload.type === 'done') {
      return 'done'
    }
  }

  const streamResponse = async (question, botMessageId, useAgent) => {
    const endpoint = useAgent ? `${API_BASE}/agent/stream` : `${API_BASE}/rag/stream`
    const response = await fetch(endpoint, {
      method: 'POST',
      headers: buildAuthHeaders(),
      body: JSON.stringify({ question })
    })

    if (!response.ok || !response.body) {
      throw new Error('Streaming unavailable')
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let finished = false

    while (!finished) {
      const { value, done } = await reader.read()

      if (done) {
        break
      }

      buffer += decoder.decode(value, { stream: true })
      const parsed = parseServerSentEvents(buffer, (payload) => {
        return applyStreamPayload(payload, botMessageId)
      })
      buffer = parsed.remainder
      finished = parsed.sawDone
    }

    const trailingBuffer = `${buffer}${decoder.decode()}`
    if (trailingBuffer.trim()) {
      const parsed = parseServerSentEvents(`${trailingBuffer}\n\n`, (payload) => {
        return applyStreamPayload(payload, botMessageId)
      })
      finished = finished || parsed.sawDone
    }

    if (finished) {
      await reader.cancel().catch(() => {})
    }
  }

  const setAgentWidgets = (messageId, widgets) => {
    setMessages((prev) => prev.map((m) => m.id === messageId ? { ...m, widgets } : m))
  }

  // Fetch real structured data from APIs using tool call args so agent actually performs operations
  const fetchStructuredData = async (toolCalls) => {
    const widgets = []
    for (const call of (toolCalls || [])) {
      try {
        if (call.tool === 'get_dashboard_summary') {
          const res = await api.get('/dashboard/summary')
          widgets.push({ tool: call.tool, data: res.data })
        } else if (call.tool === 'list_applications') {
          const params = { limit: 10, page: 1 }
          if (call.args?.status) params.status = call.args.status
          if (call.args?.loan_type) params.loan_type = call.args.loan_type
          const res = await api.get('/applications/', { params })
          widgets.push({ tool: call.tool, data: res.data, args: call.args })
        } else if (call.tool === 'get_application_details') {
          const appId = call.args?.application_id
          if (appId) {
            const res = await api.get(`/applications/${appId}`)
            widgets.push({ tool: call.tool, data: res.data })
          }
        } else if (call.tool === 'get_applicant_details') {
          const aId = call.args?.applicant_id
          if (aId) {
            const res = await api.get(`/applicants/${aId}`)
            widgets.push({ tool: call.tool, data: res.data })
          }
        }
      } catch (_) { /* skip failed tool fetches silently */ }
    }
    return widgets
  }

  const fallbackResponse = async (question, botMessageId, useAgent) => {
    const endpoint = useAgent ? '/agent/query' : '/rag/query'
    const response = await api.post(endpoint, { question })
    replaceBotMessage(
      botMessageId,
      response.data.answer || 'I could not find an answer to that question.',
      response.data.sources || [],
      response.data.tool_calls || [],
      response.data.metadata || null
    )
    if (useAgent) {
      const widgets = await fetchStructuredData(response.data.tool_calls || [])
      setAgentWidgets(botMessageId, widgets)
    }
  }

  const handleSendMessage = async (e) => {
    e.preventDefault()
    
    const question = input.trim()
    if (!question) return
    const useAgent = enableAgent && shouldUseAgent(question)

    const messageIdSeed = Date.now()
    const botMessageId = messageIdSeed + 1

    setMessages(prev => [...prev,
      { id: messageIdSeed, text: question, sender: 'user' },
      { id: botMessageId, text: '', sender: 'bot', sources: [], widgets: [] },
    ])
    setInput('')
    setLoading(true)

    try {
      await streamResponse(question, botMessageId, useAgent)
      if (useAgent) {
        // After stream done, fetch real structured data from APIs
        setMessages(prev => {
          const msg = prev.find(m => m.id === botMessageId)
          const toolCalls = msg?.toolCalls || []
          fetchStructuredData(toolCalls).then(widgets => setAgentWidgets(botMessageId, widgets))
          return prev
        })
      }
    } catch (error) {
      console.error('Error querying stream:', error)
      try {
        await fallbackResponse(question, botMessageId, useAgent)
      } catch {
        replaceBotMessage(botMessageId, 'Sorry, I encountered an error processing your question. Please try again.', [])
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="chatbot-container">
      <div className="chatbot-header">
        <p>One assistant for loan policy questions and live application intelligence</p>
      </div>

      <div className="chatbot-messages">
        {messages.map(msg => (
          <div key={msg.id} className={`message ${msg.sender}`}>
            <div className="message-content">
              {msg.sender === 'bot' ? '🤖' : '👤'} 
              <div className="message-text">
                <p>{msg.text}</p>
                {msg.sources && msg.sources.length > 0 && (
                  <div className="sources">
                    <details>
                      <summary>📖 Sources ({msg.sources.length})</summary>
                      <ul>
                        {msg.sources.map((source) => (
                          <li key={source}>
                            <small>{source}</small>
                          </li>
                        ))}
                      </ul>
                    </details>
                  </div>
                )}
                {msg.toolCalls && msg.toolCalls.length > 0 && (
                  <div className="sources">
                    <details>
                      <summary>Tool Calls ({msg.toolCalls.length})</summary>
                      <ul>
                        {msg.toolCalls.map((call, index) => (
                          <li key={`${call.tool}-${index}`}>
                            <small>{call.tool} with {JSON.stringify(call.args || {})}</small>
                          </li>
                        ))}
                      </ul>
                    </details>
                  </div>
                )}
                {msg.metadata && (
                  <div className="sources">
                    <details>
                      <summary>Trace Metadata</summary>
                      <small>Planned tools: {(msg.metadata.planned_tools || []).join(', ') || 'none'}</small>
                      <br />
                      <small>Executed tools: {(msg.metadata.executed_tools || []).join(', ') || 'none'}</small>
                      <br />
                      <small>Tool count: {msg.metadata.tool_count ?? 0}</small>
                    </details>
                  </div>
                )}
                {msg.widgets && msg.widgets.length > 0 && <AgentWidgets widgets={msg.widgets} />}
              </div>
            </div>
          </div>
        ))}
        {loading && messages[messages.length - 1]?.sender === 'bot' && !messages[messages.length - 1]?.text && (
          <div className="message bot">
            <div className="message-content">
              🤖
              <div className="message-text">
                <div className="typing-indicator">
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <form className="chatbot-input-form" onSubmit={handleSendMessage}>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about loans, applications, applicants, eligibility, EMI, or status..."
          disabled={loading}
          className="chatbot-input"
        />
        <button 
          type="submit" 
          disabled={loading || !input.trim()}
          className="btn btn-primary"
        >
          {loading ? 'Sending...' : 'Send'}
        </button>
      </form>

      <div className="chatbot-suggestions">
        <h4>Quick Questions:</h4>
        <div className="suggestion-chips">
          <button type="button" onClick={() => setInput('What documents are required for a home loan?')} className="suggestion-chip">Home loan documents</button>
          <button type="button" onClick={() => setInput('What is the minimum credit score for a personal loan?')} className="suggestion-chip">Credit score</button>
          <button type="button" onClick={() => setInput('How is my EMI calculated?')} className="suggestion-chip">EMI formula</button>
          <button type="button" onClick={() => setInput('What is the status of application 1?')} className="suggestion-chip">Application status</button>
          <button type="button" onClick={() => setInput('Give me the dashboard summary for all applications')} className="suggestion-chip">Dashboard summary</button>
        </div>
      </div>
    </div>
  )
}
