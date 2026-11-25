import { useEffect, useState } from 'react'
import axios from 'axios'

const RISK_META = {
  LOW:      { color: 'text-green-400',  bar: 'bg-green-500',  track: 'bg-green-500/15' },
  MEDIUM:   { color: 'text-yellow-400', bar: 'bg-yellow-500', track: 'bg-yellow-500/15' },
  HIGH:     { color: 'text-orange-400', bar: 'bg-orange-500', track: 'bg-orange-500/15' },
  CRITICAL: { color: 'text-red-400',    bar: 'bg-red-500',    track: 'bg-red-500/15' },
}

const TYPE_ICONS = {
  BUILD_CONFIG: '⚙️', DEPENDENCY_UPGRADE: '📦', API_REPLACEMENT: '🔄',
  IMPORT_MIGRATION: '📂', FRAMEWORK_UPDATE: '🏗️', OPENREWRITE: '✨',
  ERROR_FIX: '🔧', DEPENDENCY_ADD: '➕',
}

function GaugeBar({ label, value, max, color = 'bg-orange-500', track = 'bg-gray-800', suffix = '' }) {
  const pct = max > 0 ? Math.min((value / max) * 100, 100) : 0
  return (
    <div>
      <div className="flex justify-between text-xs mb-1.5">
        <span className="text-gray-400">{label}</span>
        <span className="text-white font-semibold">{value}{suffix}</span>
      </div>
      <div className={`w-full h-2 rounded-full ${track}`}>
        <div className={`h-2 rounded-full ${color} transition-all duration-700`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

function KPI({ label, value, sub, color = 'text-white', icon }) {
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
      <div className="flex justify-between items-start mb-3">
        <span className="text-xs text-gray-500 uppercase tracking-wide">{label}</span>
        {icon && <span className="text-xl">{icon}</span>}
      </div>
      <div className={`text-3xl font-bold ${color}`}>{value}</div>
      {sub && <div className="text-xs text-gray-600 mt-1">{sub}</div>}
    </div>
  )
}

export default function Performance() {
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    axios.get('/api/stats')
      .then(r => setStats(r.data))
      .catch(() => setError('Failed to load stats'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div className="p-6 flex items-center justify-center h-64">
      <div className="text-4xl animate-spin">⟳</div>
    </div>
  )

  if (error || !stats) return (
    <div className="p-6 max-w-xl mx-auto text-center">
      <div className="bg-red-500/10 border border-red-500/30 rounded-2xl p-8 text-red-400">
        {error || 'No data available yet. Run a migration first.'}
      </div>
    </div>
  )

  const riskTotal = Object.values(stats.risk_distribution).reduce((a, b) => a + b, 0)
  const typeTotal = Object.values(stats.change_type_distribution).reduce((a, b) => a + b, 0)
  const maxType = Math.max(...Object.values(stats.change_type_distribution), 1)

  const versionEntries = Object.entries(stats.target_version_distribution)

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Model Performance</h1>
        <p className="text-gray-500 text-sm mt-1">Aggregated metrics across all migration jobs this session</p>
      </div>

      {/* KPI row */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        <KPI label="Total Jobs" value={stats.total_jobs} icon="📊" />
        <KPI label="Success Rate" value={`${stats.success_rate}%`} color={stats.success_rate >= 80 ? 'text-green-400' : 'text-yellow-400'} icon="✅" sub={`${stats.completed} completed`} />
        <KPI label="Build Pass Rate" value={`${stats.build_success_rate}%`} color={stats.build_success_rate >= 50 ? 'text-green-400' : 'text-red-400'} icon="🏗️" />
        <KPI label="Total Changes" value={stats.total_changes_applied} color="text-orange-400" icon="🔄" />
        <KPI label="Files Modified" value={stats.total_files_modified} color="text-purple-400" icon="✏️" />
        <KPI label="Avg Changes/Job" value={stats.avg_changes_per_job} color="text-cyan-400" icon="📈" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Risk distribution */}
        <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h3 className="text-sm font-semibold text-white mb-5">Risk Distribution</h3>
          {riskTotal === 0 ? (
            <p className="text-gray-600 text-sm">No data yet.</p>
          ) : (
            <div className="space-y-4">
              {['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(risk => {
                const count = stats.risk_distribution[risk] || 0
                const pct = Math.round((count / riskTotal) * 100)
                const m = RISK_META[risk]
                return (
                  <div key={risk}>
                    <div className="flex justify-between text-xs mb-1.5">
                      <span className={m.color}>{risk}</span>
                      <span className="text-gray-500">{count} ({pct}%)</span>
                    </div>
                    <div className={`w-full h-2.5 rounded-full ${m.track}`}>
                      <div className={`h-2.5 rounded-full ${m.bar} transition-all duration-700`}
                        style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                )
              })}
              <div className="pt-2 border-t border-gray-800 text-xs text-gray-600">
                {riskTotal} total changes across {stats.completed} jobs
              </div>
            </div>
          )}
        </div>

        {/* Change type breakdown */}
        <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h3 className="text-sm font-semibold text-white mb-5">Change Types Applied</h3>
          {typeTotal === 0 ? (
            <p className="text-gray-600 text-sm">No data yet.</p>
          ) : (
            <div className="space-y-3">
              {Object.entries(stats.change_type_distribution)
                .sort((a, b) => b[1] - a[1])
                .map(([type, count]) => (
                  <div key={type} className="flex items-center gap-2">
                    <span className="text-sm w-5 shrink-0">{TYPE_ICONS[type] || '📌'}</span>
                    <div className="flex-1 min-w-0">
                      <div className="flex justify-between text-xs mb-1">
                        <span className="text-gray-400 truncate">{type.replace(/_/g, ' ')}</span>
                        <span className="text-white font-medium ml-2 shrink-0">{count}</span>
                      </div>
                      <div className="w-full bg-gray-800 h-1.5 rounded-full">
                        <div className="bg-orange-500/70 h-1.5 rounded-full transition-all"
                          style={{ width: `${(count / maxType) * 100}%` }} />
                      </div>
                    </div>
                  </div>
                ))}
            </div>
          )}
        </div>

        {/* Target version distribution */}
        <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h3 className="text-sm font-semibold text-white mb-5">Target Version Distribution</h3>
          {versionEntries.length === 0 ? (
            <p className="text-gray-600 text-sm">No data yet.</p>
          ) : (
            <div className="space-y-4">
              {versionEntries.sort((a, b) => Number(a[0]) - Number(b[0])).map(([ver, count]) => {
                const pct = Math.round((count / stats.completed) * 100)
                const colors = { '11': 'bg-blue-500', '17': 'bg-purple-500', '21': 'bg-orange-500' }
                return (
                  <div key={ver}>
                    <div className="flex justify-between text-xs mb-1.5">
                      <span className="text-gray-300 font-medium">Java {ver}</span>
                      <span className="text-gray-500">{count} job{count !== 1 ? 's' : ''} ({pct}%)</span>
                    </div>
                    <div className="w-full bg-gray-800 h-3 rounded-full">
                      <div className={`h-3 rounded-full ${colors[ver] || 'bg-gray-500'} transition-all duration-700`}
                        style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                )
              })}
            </div>
          )}

          {/* Job status donut-style */}
          <div className="mt-6 pt-5 border-t border-gray-800">
            <div className="text-xs text-gray-500 mb-3">Job Outcomes</div>
            <div className="flex gap-2">
              {[
                { label: 'Completed', value: stats.completed, color: 'bg-green-500' },
                { label: 'Failed', value: stats.failed, color: 'bg-red-500' },
                { label: 'Running', value: stats.running, color: 'bg-yellow-500' },
              ].map(s => (
                <div key={s.label} className="flex-1 text-center">
                  <div className={`w-8 h-8 ${s.color} rounded-lg flex items-center justify-center text-white text-sm font-bold mx-auto mb-1`}>
                    {s.value}
                  </div>
                  <div className="text-xs text-gray-600">{s.label}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Model info */}
      <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
        <h3 className="text-sm font-semibold text-white mb-5">AI Stack Configuration</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { label: 'LLM Provider', value: 'Groq API', sub: 'Free tier', icon: '🤖' },
            { label: 'Active Model', value: stats.model, sub: 'Chat completions', icon: '🧠' },
            { label: 'Embedding Model', value: stats.embedding_model, sub: 'Runs locally', icon: '🔢' },
            { label: 'Vector Store', value: 'FAISS', sub: `${25} documents indexed`, icon: '📚' },
          ].map(s => (
            <div key={s.label} className="bg-gray-800 rounded-xl p-4">
              <div className="flex items-center gap-2 mb-2">
                <span className="text-lg">{s.icon}</span>
                <span className="text-xs text-gray-500">{s.label}</span>
              </div>
              <div className="text-sm font-semibold text-white truncate">{s.value}</div>
              <div className="text-xs text-gray-600 mt-0.5">{s.sub}</div>
            </div>
          ))}
        </div>

        {/* LLM budget breakdown */}
        <div className="mt-5 pt-5 border-t border-gray-800">
          <div className="text-xs text-gray-500 mb-3">LLM Call Budget per Migration</div>
          <div className="grid grid-cols-3 gap-3">
            {[
              { label: 'Plan Generation', calls: 1, color: 'text-blue-400' },
              { label: 'Report Summary', calls: 1, color: 'text-purple-400' },
              { label: 'Error Resolution', calls: '1 per retry', color: 'text-orange-400' },
            ].map(b => (
              <div key={b.label} className="bg-gray-800 rounded-lg p-3">
                <div className={`text-sm font-bold ${b.color}`}>{b.calls}</div>
                <div className="text-xs text-gray-500 mt-0.5">{b.label}</div>
              </div>
            ))}
          </div>
          <div className="mt-3 flex gap-4 text-xs text-gray-600">
            <span>Best case: <span className="text-green-400 font-medium">3 calls</span></span>
            <span>Typical: <span className="text-yellow-400 font-medium">5–7 calls</span></span>
            <span>Worst: <span className="text-red-400 font-medium">10–12 calls</span></span>
          </div>
        </div>
      </div>

      {stats.total_jobs === 0 && (
        <div className="bg-gray-900 border border-gray-800 border-dashed rounded-2xl p-10 text-center">
          <div className="text-3xl mb-3">📊</div>
          <p className="text-gray-500 text-sm">Run your first migration to see performance metrics here.</p>
        </div>
      )}
    </div>
  )
}
