import { useEffect, useState } from 'react'
import axios from 'axios'

const CATEGORIES = {
  'j8_11':      { label: 'Java 8→11',      color: 'bg-blue-500/15 text-blue-400 border-blue-500/30' },
  'j11_17':     { label: 'Java 11→17',     color: 'bg-purple-500/15 text-purple-400 border-purple-500/30' },
  'j17_21':     { label: 'Java 17→21',     color: 'bg-orange-500/15 text-orange-400 border-orange-500/30' },
  'sb':         { label: 'Spring Boot',    color: 'bg-green-500/15 text-green-400 border-green-500/30' },
  'dep':        { label: 'Dependencies',   color: 'bg-cyan-500/15 text-cyan-400 border-cyan-500/30' },
  'maven':      { label: 'Build Tools',    color: 'bg-yellow-500/15 text-yellow-400 border-yellow-500/30' },
  'gradle':     { label: 'Build Tools',    color: 'bg-yellow-500/15 text-yellow-400 border-yellow-500/30' },
  'deprecated': { label: 'Deprecated APIs',color: 'bg-red-500/15 text-red-400 border-red-500/30' },
  'openrewrite':{ label: 'OpenRewrite',    color: 'bg-pink-500/15 text-pink-400 border-pink-500/30' },
  'module':     { label: 'Module System',  color: 'bg-indigo-500/15 text-indigo-400 border-indigo-500/30' },
}

const OFFICIAL_COLOR = 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30'

const FILTER_LABELS = {
  all: 'All', official: '✓ Official', static: 'Static',
  'j8_11': 'Java 8→11', 'j11_17': 'Java 11→17', 'j17_21': 'Java 17→21',
  'sb': 'Spring Boot', 'dep': 'Dependencies', 'deprecated': 'Deprecated APIs',
}

function getCategory(doc) {
  if (doc.source === 'official') return { key: 'official', label: 'Official Docs', color: OFFICIAL_COLOR }
  const id = doc.id || ''
  for (const [prefix, meta] of Object.entries(CATEGORIES)) {
    if (id.startsWith(prefix)) return { key: prefix, ...meta }
  }
  return { key: 'other', label: 'General', color: 'bg-gray-700 text-gray-400 border-gray-600' }
}

export default function KnowledgeBase() {
  const [docs, setDocs] = useState([])
  const [summary, setSummary] = useState(null)
  const [loading, setLoading] = useState(true)
  const [rebuilding, setRebuilding] = useState(false)
  const [rebuildMsg, setRebuildMsg] = useState('')
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState('all')
  const [expanded, setExpanded] = useState(null)

  const loadDocs = () => {
    setLoading(true)
    axios.get('/api/knowledge')
      .then(r => { setDocs(r.data.documents || []); setSummary(r.data.summary || null) })
      .catch(() => {})
      .finally(() => setLoading(false))
  }

  useEffect(() => { loadDocs() }, [])

  const handleRebuild = async () => {
    setRebuilding(true)
    setRebuildMsg('')
    try {
      const r = await axios.post('/api/knowledge/rebuild')
      const s = r.data.summary
      setRebuildMsg(`Rebuilt: ${s.official} official chunks + ${s.static} static docs indexed`)
      loadDocs()
    } catch (e) {
      setRebuildMsg('Rebuild failed: ' + (e.response?.data?.detail || e.message))
    } finally {
      setRebuilding(false)
    }
  }

  const filtered = docs.filter(d => {
    const cat = getCategory(d)
    if (filter === 'official') return d.source === 'official'
    if (filter === 'static') return d.source !== 'official'
    const matchFilter = filter === 'all' || cat.key === filter
    const matchSearch = !search ||
      d.title.toLowerCase().includes(search.toLowerCase()) ||
      d.content.toLowerCase().includes(search.toLowerCase())
    return matchFilter && matchSearch
  })

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">

      {/* Header */}
      <div className="flex items-start justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">Knowledge Base</h1>
          <p className="text-gray-500 text-sm mt-1">
            {docs.length} documents indexed in FAISS
            {summary && (
              <span className="ml-2">
                <span className="text-emerald-400 font-medium">{summary.official} official</span>
                <span className="text-gray-600"> + </span>
                <span className="text-gray-400">{summary.static} static</span>
              </span>
            )}
          </p>
        </div>
        <div className="flex items-center gap-3 flex-wrap">
          <div className="flex items-center gap-2 px-3 py-1.5 bg-purple-500/10 border border-purple-500/30 rounded-full">
            <span className="w-2 h-2 bg-purple-400 rounded-full" />
            <span className="text-xs text-purple-400 font-medium">FAISS Index Active</span>
          </div>
          <button onClick={handleRebuild} disabled={rebuilding}
            className="px-4 py-1.5 bg-emerald-500/10 hover:bg-emerald-500/20 border border-emerald-500/30 text-emerald-400 rounded-full text-xs font-medium transition-all disabled:opacity-50 flex items-center gap-1.5">
            {rebuilding
              ? <><span className="animate-spin inline-block">⟳</span> Fetching official docs...</>
              : '🔄 Rebuild from Official Sources'}
          </button>
        </div>
      </div>

      {/* Rebuild result */}
      {rebuildMsg && (
        <div className={`text-xs px-4 py-2.5 rounded-xl border ${
          rebuildMsg.startsWith('Rebuilt')
            ? 'bg-green-500/10 border-green-500/20 text-green-400'
            : 'bg-red-500/10 border-red-500/20 text-red-400'
        }`}>
          {rebuildMsg.startsWith('Rebuilt') ? '✓' : '✗'} {rebuildMsg}
        </div>
      )}

      {/* Source summary cards */}
      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { label: 'Total Indexed', value: summary.total, color: 'text-white' },
            { label: 'Official Docs', value: summary.official, color: 'text-emerald-400', sub: 'Oracle + Spring + OpenJDK' },
            { label: 'Static Fallback', value: summary.static, color: 'text-gray-400', sub: 'Built-in migration_docs.py' },
            { label: 'Source', value: summary.source === 'official+static' ? 'Live + Static' : 'Static Only',
              color: summary.source === 'official+static' ? 'text-emerald-400' : 'text-yellow-400' },
          ].map(s => (
            <div key={s.label} className="bg-gray-900 border border-gray-800 rounded-xl p-4">
              <div className="text-xs text-gray-500 mb-1">{s.label}</div>
              <div className={`text-xl font-bold ${s.color}`}>{s.value}</div>
              {s.sub && <div className="text-xs text-gray-600 mt-0.5">{s.sub}</div>}
            </div>
          ))}
        </div>
      )}

      {/* How RAG works */}
      <div className="bg-gray-900 border border-gray-800 rounded-2xl p-5">
        <div className="flex items-center gap-3 mb-3">
          <span className="text-xl">🧠</span>
          <span className="text-sm font-semibold text-white">How RAG Works in This Platform</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 text-xs text-gray-500">
          {[
            { n: '1', label: 'Fetch', desc: 'Official Java/Spring release notes fetched live from Oracle, OpenJDK, GitHub' },
            { n: '2', label: 'Embed', desc: 'Docs converted to vectors via sentence-transformers (all-MiniLM-L6-v2)' },
            { n: '3', label: 'Index', desc: 'Vectors stored in FAISS for fast cosine similarity search' },
            { n: '4', label: 'Augment', desc: '5 queries per migration, top-3 docs each injected into LLM prompt' },
          ].map(s => (
            <div key={s.n} className="flex gap-2">
              <div className="w-5 h-5 bg-orange-500 rounded text-white text-xs flex items-center justify-center font-bold shrink-0 mt-0.5">{s.n}</div>
              <div>
                <div className="text-gray-300 font-medium mb-0.5">{s.label}</div>
                <div>{s.desc}</div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Official sources list */}
      <div className="bg-gray-900 border border-gray-800 rounded-2xl p-5">
        <div className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Official Sources</div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
          {[
            { label: 'JDK 11 Migration Guide', url: 'https://docs.oracle.com/en/java/javase/11/migrate/index.html' },
            { label: 'JDK 17 Migration Guide', url: 'https://docs.oracle.com/en/java/javase/17/migrate/index.html' },
            { label: 'JDK 21 Migration Guide', url: 'https://docs.oracle.com/en/java/javase/21/migrate/index.html' },
            { label: 'Java 11 Release Notes', url: 'https://www.oracle.com/java/technologies/javase/11-relnote-issues.html' },
            { label: 'Java 17 Release Notes', url: 'https://www.oracle.com/java/technologies/javase/17-relnote-issues.html' },
            { label: 'Java 21 Release Notes', url: 'https://www.oracle.com/java/technologies/javase/21-relnote-issues.html' },
            { label: 'Spring Boot 3.0 Migration Guide', url: 'https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-3.0-Migration-Guide' },
            { label: 'Spring Boot 3.2 Release Notes', url: 'https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-3.2-Release-Notes' },
            { label: 'JEP 444: Virtual Threads', url: 'https://openjdk.org/jeps/444' },
            { label: 'JEP 395: Records', url: 'https://openjdk.org/jeps/395' },
            { label: 'JEP 409: Sealed Classes', url: 'https://openjdk.org/jeps/409' },
            { label: 'JEP 441: Pattern Matching for Switch', url: 'https://openjdk.org/jeps/441' },
          ].map(s => (
            <a key={s.label} href={s.url} target="_blank" rel="noopener noreferrer"
              className="flex items-center gap-2 px-3 py-2 bg-gray-800 hover:bg-gray-700 rounded-lg transition-all group">
              <span className="text-emerald-500 shrink-0">↗</span>
              <span className="text-gray-400 group-hover:text-white transition-all truncate">{s.label}</span>
            </a>
          ))}
        </div>
      </div>

      {/* Search + filter */}
      <div className="flex flex-col sm:flex-row gap-3">
        <input value={search} onChange={e => setSearch(e.target.value)}
          placeholder="Search documents..."
          className="flex-1 bg-gray-900 border border-gray-800 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-orange-500" />
        <div className="flex gap-1 bg-gray-900 border border-gray-800 rounded-xl p-1 flex-wrap">
          {Object.entries(FILTER_LABELS).map(([key, label]) => (
            <button key={key} onClick={() => setFilter(key)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all
                ${filter === key ? 'bg-orange-500 text-white' : 'text-gray-400 hover:text-white'}`}>
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="text-xs text-gray-600">{filtered.length} of {docs.length} documents</div>

      {/* Doc grid */}
      {loading ? (
        <div className="text-center py-16 text-gray-600">
          <div className="text-3xl animate-spin mb-3">⟳</div>Loading knowledge base...
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {filtered.map((doc, i) => {
            const cat = getCategory(doc)
            const isOpen = expanded === (doc.id || i)
            const isOfficial = doc.source === 'official'
            return (
              <div key={doc.id || i}
                className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden hover:border-gray-700 transition-all">
                <div className="p-4 cursor-pointer" onClick={() => setExpanded(isOpen ? null : (doc.id || i))}>
                  <div className="flex items-start justify-between gap-3 mb-2">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className={`text-xs font-medium px-2 py-0.5 rounded-full border ${cat.color} shrink-0`}>
                        {cat.label}
                      </span>
                      {isOfficial && (
                        <span className="text-xs font-medium px-2 py-0.5 rounded-full border bg-emerald-500/10 text-emerald-400 border-emerald-500/30 shrink-0">
                          ✓ Official
                        </span>
                      )}
                    </div>
                    <span className="text-gray-600 text-xs shrink-0">{isOpen ? '▲' : '▼'}</span>
                  </div>
                  <h3 className="text-sm font-semibold text-white leading-snug">{doc.title}</h3>
                  {!isOpen && (
                    <p className="text-xs text-gray-600 mt-1.5 line-clamp-2 leading-relaxed">
                      {doc.content.slice(0, 120)}...
                    </p>
                  )}
                </div>
                {isOpen && (
                  <div className="border-t border-gray-800 px-4 py-4">
                    <p className="text-xs text-gray-400 leading-relaxed whitespace-pre-wrap max-h-64 overflow-y-auto">{doc.content}</p>
                    <div className="mt-3 pt-3 border-t border-gray-800 flex items-center justify-between flex-wrap gap-2">
                      <span className="font-mono text-xs text-gray-700">{doc.id}</span>
                      <div className="flex items-center gap-2 flex-wrap">
                        {doc.tags?.map(t => (
                          <span key={t} className="text-xs bg-gray-800 text-gray-500 px-1.5 py-0.5 rounded">{t}</span>
                        ))}
                        <span className="text-xs text-gray-600">{doc.content.length} chars</span>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}

      {!loading && filtered.length === 0 && (
        <div className="bg-gray-900 border border-gray-800 border-dashed rounded-2xl p-10 text-center">
          <div className="text-3xl mb-3">🔍</div>
          <p className="text-gray-500 text-sm">No documents match your search.</p>
        </div>
      )}
    </div>
  )
}
