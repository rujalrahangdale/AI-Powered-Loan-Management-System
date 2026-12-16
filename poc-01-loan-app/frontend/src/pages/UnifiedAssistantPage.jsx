import { useState } from 'react'
import RAGChatbotPage from './RAGChatbotPage'
import Phase2ChatbotPage from './Phase2ChatbotPage'
import Phase4ChatbotPage from './Phase4ChatbotPage'

function hasAdminRole() {
  const role = localStorage.getItem('role')
  return role === 'loan_officer' || role === 'branch_manager'
}

export default function UnifiedAssistantPage() {
  const isAdmin = hasAdminRole()
  const [activeTab, setActiveTab] = useState('ai')
  const tabs = [
    { id: 'ai', label: 'AI Assistant', description: 'Ask questions and query live loan data' },
    { id: 'faq', label: 'FAQ Bot', description: 'Search the loan policy manual' },
    ...(isAdmin ? [{ id: 'mcp', label: 'MCP Chat', description: 'Run auditable operational actions' }] : []),
  ]

  return (
    <div className="assistant-workspace">
      <header className="assistant-header">
        <div>
          <p className="eyebrow">Intelligence workspace</p>
          <h1>Loan Assistant Hub</h1>
          <p>One place for policy answers, live application questions, and operational support.</p>
        </div>
        <span className="assistant-security">● {isAdmin ? 'Admin tools enabled' : 'User access'}</span>
      </header>

      <nav className="assistant-tabs" aria-label="Assistant tools">
        {tabs.map(tab => (
          <button
            key={tab.id}
            type="button"
            className={activeTab === tab.id ? 'assistant-tab active' : 'assistant-tab'}
            onClick={() => setActiveTab(tab.id)}
          >
            <strong>{tab.label}</strong>
            <span>{tab.description}</span>
          </button>
        ))}
      </nav>

      <main className="assistant-panel">
        {activeTab === 'ai' && <RAGChatbotPage />}
        {activeTab === 'faq' && <Phase2ChatbotPage />}
        {activeTab === 'mcp' && isAdmin && (
          <div className="assistant-mcp-wrap">
            <Phase4ChatbotPage />
          </div>
        )}
      </main>
    </div>
  )
}
