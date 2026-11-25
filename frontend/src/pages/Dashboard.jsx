import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'

const FEATURES = [
  { icon: '🔍', title: 'Version Detection', desc: 'Auto-detects Java version, build tool, frameworks & all dependencies' },
  { icon: '🧠', title: 'RAG Knowledge Base', desc: 'FAISS vector search over 25+ Java migration docs for accurate planning' },
  { icon: '⚡', title: 'AI-Powered Planning', desc: 'Groq LLM generates a structured, step-by-step migration plan' },
  { icon: '🔧', title: 'Auto Transformation', desc: 'OpenRewrite + 30+ regex rules fix deprecated APIs, imports, JUnit 4→5' },
  { icon: '🏗️', title: 'Build Validation', desc: 'Runs Maven/Gradle build and tests to verify migration success' },
  { icon: '📋', title: 'Full Audit Report', desc: 'Every change logged with before/after/reason/risk for full traceability' },
]

const PIPELINE = [
  { n: 1, label: 'Version Detection', color: 'bg-blue-500' },
  { n: 2, label: 'Code Analysis', color: 'bg-indigo-500' },
  { n: 3, label: 'RAG Retrieval', color: 'bg-purple-500' },
  { n: 4, label: 'AI Planning', color: 'bg-violet-500' },
  { n: 5, label: 'Transformation', color: 'bg-orange-500' },
  { n: 6, label: 'Change Tracking', color: 'bg-yellow-500' },
  { n: 7, label: 'Build Validation', color: 'bg-cyan-500' },
  { n: 8, label: 'Error Resolution', color: 'bg-red-500' },
  { n: 9, label: 'Report Generation', color: 'bg-green-500' },
]

export default function Dashboard() {
  const navigate = useNavigate()
  const [history, setHistory] = useState([])

  useEffect(() => {
    try {
      const stored = JSON.parse(localStorage.getItem('migration_history') || '[]')
      setHistory(stored)
    } catch { }
  }, [])

  const clearHistory = () => {
    localStorage.removeItem('migration_history')
    setHistory([])
  }

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-8">
      {/* Hero */}
      <div className="relative bg-gradient-to-br from-gray-900 via-gray-900 to-orange-950/30 rounded-2xl border border-gray-800 p-8 overflow-hidden">
        <div className="absolute top-0 right-0 w-64 h-64 bg-orange-500/5 rounded-full -translate-y-1/2 translate-x-1/2" />
        <div className="relative">
          <div className="flex items-center gap-2 mb-3">
            <span className="px-2 py-0.5 bg-orange-500/20 text-orange-400 text-xs rounded-full font-medium">AI-Powered</span>
            <span className="px-2 py-0.5 bg-blue-500/20 text-blue-400 text-xs rounded-full font-medium">Groq LLM</span>
            <span className="px-2 py-0.5 bg-purple-500/20 text-purple-400 text-xs rounded-full font-medium">RAG + FAISS</span>
          </div>
          <h1 className="text-3xl font-bold text-white mb-2">Java Modernization Agent</h1>
          <p className="text-gray-400 max-w-xl mb-6">
            Automatically migrate your Java 8/11 projects to Java 17 or 21 using AI planning,
            rule-based transforms, and build validation — with a full audit trail.
          </p>
          <button onClick={() => navigate('/migrate')}
            className="px-6 py-3 bg-orange-500 hover:bg-orange-600 text-white font-semibold rounded-xl transition-all flex items-center gap-2 text-sm">
            ⚡ Start New Migration
          </button>
        </div>
      </div>

      {/* Pipeline visualization */}
      <div>
        <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">9-Step Migration Pipeline</h2>
        <div className="flex items-center gap-0 overflow-x-auto pb-2">
          {PIPELINE.map((step, i) => (
            <div key={step.n} className="flex items-center shrink-0">
              <div className="flex flex-col items-center gap-1.5">
                <div className={`w-9 h-9 ${step.color} rounded-lg flex items-center justify-center text-white text-xs font-bold shadow-lg`}>
                  {step.n}
                </div>
                <span className="text-xs text-gray-500 text-center w-16 leading-tight">{step.label}</span>
              </div>
              {i < PIPELINE.length - 1 && (
                <div className="w-6 h-px bg-gray-700 mx-1 mb-4 shrink-0" />
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Feature grid */}
      <div>
        <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">Platform Capabilities</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {FEATURES.map(f => (
            <div key={f.title} className="bg-gray-900 border border-gray-800 rounded-xl p-5 hover:border-gray-700 transition-all">
              <div className="text-2xl mb-3">{f.icon}</div>
              <div className="text-sm font-semibold text-white mb-1">{f.title}</div>
              <div className="text-xs text-gray-500 leading-relaxed">{f.desc}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Migration history */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider">Recent Migrations</h2>
          {history.length > 0 && (
            <button onClick={clearHistory} className="text-xs text-gray-600 hover:text-gray-400 transition-all">
              Clear history
            </button>
          )}
        </div>
        {history.length === 0 ? (
          <div className="bg-gray-900 border border-gray-800 border-dashed rounded-xl p-10 text-center">
            <div className="text-3xl mb-3">📂</div>
            <p className="text-gray-500 text-sm">No migrations yet. Start your first migration above.</p>
          </div>
        ) : (
          <div className="space-y-2">
            {history.slice().reverse().map((h, i) => (
              <div key={i}
                className="bg-gray-900 border border-gray-800 rounded-xl px-5 py-4 flex items-center gap-4 hover:border-gray-700 cursor-pointer transition-all"
                onClick={() => navigate(h.report ? `/report/${h.jobId}` : `/status/${h.jobId}`)}>
                <div className={`w-2 h-2 rounded-full shrink-0 ${h.status === 'COMPLETED' ? 'bg-green-400' : h.status === 'FAILED' ? 'bg-red-400' : 'bg-yellow-400'}`} />
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium text-white truncate">{h.fileName || 'Java Project'}</div>
                  <div className="text-xs text-gray-500 mt-0.5">
                    Java {h.sourceVersion || '?'} → Java {h.targetVersion} &nbsp;·&nbsp; {new Date(h.startedAt).toLocaleString()}
                  </div>
                </div>
                <div className="flex items-center gap-3 shrink-0">
                  <span className={`text-xs font-medium px-2 py-0.5 rounded-full
                    ${h.status === 'COMPLETED' ? 'bg-green-500/15 text-green-400' :
                      h.status === 'FAILED' ? 'bg-red-500/15 text-red-400' :
                      'bg-yellow-500/15 text-yellow-400'}`}>
                    {h.status}
                  </span>
                  <span className="text-gray-600 text-xs">→</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Stack info */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: 'LLM', value: 'Groq API', sub: 'gpt-oss-120b' },
          { label: 'Embeddings', value: 'sentence-transformers', sub: 'all-MiniLM-L6-v2' },
          { label: 'Vector Store', value: 'FAISS', sub: 'Local / offline' },
          { label: 'Transforms', value: 'OpenRewrite', sub: '+ 30 regex rules' },
        ].map(s => (
          <div key={s.label} className="bg-gray-900 border border-gray-800 rounded-xl p-4">
            <div className="text-xs text-gray-500 mb-1">{s.label}</div>
            <div className="text-sm font-semibold text-white">{s.value}</div>
            <div className="text-xs text-gray-600 mt-0.5">{s.sub}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
