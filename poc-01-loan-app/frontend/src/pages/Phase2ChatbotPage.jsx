import RAGChatbotPage from './RAGChatbotPage'

export default function Phase2ChatbotPage() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: 'calc(100vh - 60px)' }}>
      <div style={{ padding: '0.75rem 1.5rem', background: '#f0f4ff', borderBottom: '1px solid #dde3f0' }}>
        <strong>Phase 2 — RAG Chatbot</strong>
        <span style={{ marginLeft: '1rem', color: '#666', fontSize: '0.875rem' }}>
          Answers questions from the loan user manual using ChromaDB + LangChain
        </span>
      </div>
      <RAGChatbotPage enableAgent={false} />
    </div>
  )
}
