import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'

const STATUS_META = {
  completed: { color: 'text-green-400', bg: 'bg-green-500/10 border-green-500/20', dot: 'bg-green-400', label: 'Completed' },
  failed:    { color: 'text-red-400',   bg: 'bg-red-500/10 border-red-500/20',     dot: 'bg-red-400',   label: 'Failed' },
  pending:   { color: 'text-gray-400',  bg: 'bg-gray-800 border-gray-700',         dot: 'bg-gray-400',  label: 'Pending' },
  analyzing: { color: 'text-blue-400',  bg: 'bg-blue-500/10 border-blue-500/20',   dot: 'bg-blue-400',  label: 'Analyzing' },
  planning:  { color: 'text-purple-400',bg: 'bg-purple-500/10 border-purple-500/20',dot:'bg-purple-400', label: 'Planning' },
  transforming:{ color:'text-yellow-400',bg:'bg-yellow-500/10 border-yellow-500/20',dot:'bg-yellow-400', label:'Transforming'},
  validating:{ color: 'text-cyan-400',  bg: 'bg-cyan-500/10 border-cyan-500/20',   dot: 'bg-cyan-400',  label: 'Validating' },
  fixing:    { color: 'text-orange-400',bg: 'bg-orange-500/10 border-orange-500/20',dot:'bg-orange-400', label: 'Fixing' },
}

const RISK_COLOR = { LOW: 'text-green-400', MEDIUM: 'text-yellow-400', HIGH: 'text-orange-400', CRITICAL: 'text-red-400' }

function duration(start, end) {
  if (!start) return '—'
  const ms = new Date(end || Date.now()) - new Date(start)
  const s = Math.floor(ms / 1000)
  return s < 60 ? `${s}s` : `${Math.floor(s / 60)}m ${s % 60}s`
}

export default function History() {
  const navigate = useNavigate()
  const [jobs, setJobs] = useState([])
  const [filter, setFilter] = useState('all')
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState(null)

  useEffect(() => {
    axios.get('/api/jobs')
      .then(r => setJobs(r.data.jobs || []))
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  const filtered = jobs.filter(j => {
    const matchFilter = filter === 'all' || j.status === filter
    const matchSearch = !search || j.job_id.includes(search) ||
      j.report?.source_version?.includes(search) ||
      j.report?.target_version?.includes(search)
    return matchFilter && matchSearch
  })

  const counts = jobs.reduce((a, j) => { a[j.status] = (a[j.status] || 0) + 1; return a }, {})

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Migration History</h1>
        <p className="text-gray-500 text-sm mt-1">All migration jobs from this session</p>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: 'Total Jobs', value: jobs.length, color: 'text-white' },
          { label: 'Completed', value: counts.completed || 0, color: 'text-green-400' },
          { label: 'Failed', value: counts.failed || 0, color: 'text-red-400' },
          { label: 'Running', value: jobs.length - (counts.completed || 0) - (counts.failed || 0), color: 'text-yellow-400' },
        ].map(s => (
          <div key={s.label} className="bg-gray-900 border border-gray-800 rounded-xl p-4 text-center">
            <div className={`text-2xl font-bold ${s.color}`}>{s.value}</div>
            <div className="text-xs text-gray-500 mt-1">{s.label}</div>
          </div>
        ))}
      </div>

      {/* Filters + search */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex gap-1 bg-gray-900 border border-gray-800 rounded-xl p-1">
          {['all', 'completed', 'failed', 'analyzing', 'transforming'].map(f => (
            <button key={f} onClick={() => setFilter(f)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all capitalize
                ${filter === f ? 'bg-orange-500 text-white' : 'text-gray-400 hover:text-white'}`}>
              {f} {f !== 'all' && counts[f] ? `(${counts[f]})` : ''}
            </button>
          ))}
        </div>
        <input value={search} onChange={e => setSearch(e.target.value)}
          placeholder="Search by job ID or version..."
          className="flex-1 min-w-48 bg-gray-900 border border-gray-800 rounded-xl px-4 py-2 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-orange-500" />
      </div>

      {/* Job list */}
      {loading ? (
        <div className="text-center py-16 text-gray-600">
          <div className="text-3xl animate-spin mb-3">⟳</div>Loading jobs...
        </div>
      ) : filtered.length === 0 ? (
        <div className="bg-gray-900 border border-gray-800 border-dashed rounded-2xl p-12 text-center">
          <div className="text-3xl mb-3">📂</div>
          <p className="text-gray-500 text-sm">No jobs found. Start a migration to see history here.</p>
        </div>
      ) : (
        <div className="space-y-2">
          {filtered.slice().reverse().map(job => {
            const meta = STATUS_META[job.status] || STATUS_META.pending
            const isSelected = selected === job.job_id
            const r = job.report
            return (
              <div key={job.job_id}>
                <div
                  className={`border rounded-xl px-5 py-4 cursor-pointer transition-all hover:border-gray-600 ${meta.bg}`}
                  onClick={() => setSelected(isSelected ? null : job.job_id)}>
                  <div className="flex items-center gap-4">
                    <div className={`w-2.5 h-2.5 rounded-full shrink-0 ${meta.dot}`} />
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs text-gray-400">{job.job_id.slice(0, 16)}...</span>
                        {r && (
                          <span className="text-xs text-gray-500">
                            Java {r.source_version} → {r.target_version}
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-gray-600 mt-0.5">
                        {r ? new Date(r.started_at).toLocaleString() : 'In progress'}
                        {r && <span className="ml-2">· {duration(r.started_at, r.completed_at)}</span>}
                      </div>
                    </div>
                    <div className="flex items-center gap-3 shrink-0">
                      {r && (
                        <>
                          <span className="text-xs text-gray-500">{r.files_modified} files</span>
                          <span className="text-xs text-gray-500">{r.change_log?.length || 0} changes</span>
                          <span className={`text-xs font-medium ${r.build_status === 'SUCCESS' ? 'text-green-400' : 'text-red-400'}`}>
                            {r.build_status === 'SUCCESS' ? '✓ Build' : '✗ Build'}
                          </span>
                        </>
                      )}
                      <span className={`text-xs font-semibold px-2 py-0.5 rounded-full border ${meta.bg} ${meta.color}`}>
                        {meta.label}
                      </span>
                      <span className="text-gray-600 text-xs">{isSelected ? '▲' : '▼'}</span>
                    </div>
                  </div>
                </div>

                {/* Expanded detail */}
                {isSelected && r && (
                  <div className="bg-gray-900 border border-t-0 border-gray-800 rounded-b-xl px-5 py-4 space-y-4">
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                      {[
                        { label: 'Files Scanned', value: r.files_scanned },
                        { label: 'Files Modified', value: r.files_modified },
                        { label: 'Dependencies Updated', value: r.dependencies_updated },
                        { label: 'Build Attempts', value: r.build_attempts },
                      ].map(s => (
                        <div key={s.label} className="bg-gray-800 rounded-lg p-3 text-center">
                          <div className="text-lg font-bold text-white">{s.value}</div>
                          <div className="text-xs text-gray-500 mt-0.5">{s.label}</div>
                        </div>
                      ))}
                    </div>

                    {/* Risk breakdown mini */}
                    <div>
                      <div className="text-xs text-gray-500 mb-2">Risk Distribution</div>
                      <div className="flex gap-3 flex-wrap">
                        {Object.entries(
                          (r.change_log || []).reduce((a, c) => { a[c.risk_level] = (a[c.risk_level] || 0) + 1; return a }, {})
                        ).map(([risk, count]) => (
                          <span key={risk} className={`text-xs font-medium ${RISK_COLOR[risk]}`}>
                            {risk}: {count}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div className="flex gap-3">
                      <button onClick={() => navigate(`/report/${job.job_id}`)}
                        className="px-4 py-2 bg-orange-500 hover:bg-orange-600 text-white rounded-lg text-xs font-semibold transition-all">
                        View Full Report →
                      </button>
                      <a href={`/api/migrate/${job.job_id}/download`}
                        className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg text-xs transition-all">
                        ⬇ Download ZIP
                      </a>
                    </div>
                  </div>
                )}

                {/* Running job actions */}
                {isSelected && !r && (
                  <div className="bg-gray-900 border border-t-0 border-gray-800 rounded-b-xl px-5 py-4">
                    <button onClick={() => navigate(`/status/${job.job_id}`)}
                      className="px-4 py-2 bg-orange-500 hover:bg-orange-600 text-white rounded-lg text-xs font-semibold transition-all">
                      Watch Live →
                    </button>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
