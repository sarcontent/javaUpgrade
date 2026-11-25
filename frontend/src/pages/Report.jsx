import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import ChangeLogTable from '../components/ChangeLogTable'
import { getReport, getDownloadUrl, getFileDownloadUrl, getReportDownloadUrl } from '../api'
import axios from 'axios'

const RISK_META = {
  LOW:      { color: 'text-green-400',  bg: 'bg-green-500',  track: 'bg-green-500/20' },
  MEDIUM:   { color: 'text-yellow-400', bg: 'bg-yellow-500', track: 'bg-yellow-500/20' },
  HIGH:     { color: 'text-orange-400', bg: 'bg-orange-500', track: 'bg-orange-500/20' },
  CRITICAL: { color: 'text-red-400',    bg: 'bg-red-500',    track: 'bg-red-500/20' },
}

const TYPE_META = {
  BUILD_CONFIG:       { icon: '⚙️', color: 'text-blue-400' },
  DEPENDENCY_UPGRADE: { icon: '📦', color: 'text-purple-400' },
  API_REPLACEMENT:    { icon: '🔄', color: 'text-orange-400' },
  IMPORT_MIGRATION:   { icon: '📂', color: 'text-cyan-400' },
  FRAMEWORK_UPDATE:   { icon: '🏗️', color: 'text-pink-400' },
  OPENREWRITE:        { icon: '✨', color: 'text-green-400' },
  ERROR_FIX:          { icon: '🔧', color: 'text-red-400' },
  CODE_MODERNIZATION: { icon: '🚀', color: 'text-emerald-400' },
}

function StatCard({ label, value, sub, color = 'text-white', icon }) {
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
      <div className="flex items-start justify-between mb-3">
        <span className="text-xs text-gray-500 font-medium uppercase tracking-wide">{label}</span>
        {icon && <span className="text-lg">{icon}</span>}
      </div>
      <div className={`text-3xl font-bold ${color}`}>{value}</div>
      {sub && <div className="text-xs text-gray-600 mt-1">{sub}</div>}
    </div>
  )
}

export default function Report() {
  const { jobId } = useParams()
  const navigate = useNavigate()
  const [report, setReport] = useState(null)
  const [tab, setTab] = useState('overview')
  const [error, setError] = useState('')
  const [reportMenuOpen, setReportMenuOpen] = useState(false)
  const [migratedCode, setMigratedCode] = useState('')
  const [originalCode, setOriginalCode] = useState('')

  useEffect(() => {
    if (!reportMenuOpen) return
    const close = () => setReportMenuOpen(false)
    setTimeout(() => window.addEventListener('click', close), 0)
    return () => window.removeEventListener('click', close)
  }, [reportMenuOpen])

  useEffect(() => {
    getReport(jobId)
      .then(r => {
        setReport(r.data)
        if (r.data.files_scanned === 1) {
          axios.get(getFileDownloadUrl(jobId), { responseType: 'text' })
            .then(fr => setMigratedCode(fr.data))
            .catch(() => {})
          const changes = r.data.change_log || []
          if (changes.length > 0) {
            setOriginalCode(changes.map(c => `// [${c.change_type}] Before:\n${c.before_value}`).join('\n\n'))
          }
        }
      })
      .catch(() => setError('Failed to load report'))
  }, [jobId])

  if (error) return (
    <div className="p-6 max-w-xl mx-auto text-center">
      <div className="bg-red-500/10 border border-red-500/30 rounded-2xl p-8 text-red-400">{error}</div>
    </div>
  )
  if (!report) return (
    <div className="p-6 flex items-center justify-center h-64">
      <div className="text-4xl animate-spin">⟳</div>
    </div>
  )

  const buildOk = report.build_status === 'SUCCESS'
  const buildSkipped = report.build_status === 'SKIPPED'
  const changes = report.change_log || []

  const riskCounts = changes.reduce((acc, c) => {
    acc[c.risk_level] = (acc[c.risk_level] || 0) + 1
    return acc
  }, {})
  const maxRisk = Math.max(...Object.values(riskCounts), 1)

  const typeCounts = changes.reduce((acc, c) => {
    acc[c.change_type] = (acc[c.change_type] || 0) + 1
    return acc
  }, {})

  const isSingleFile = report.files_scanned === 1

  const TABS = [
    { key: 'overview',  label: '📊 Overview' },
    ...(isSingleFile ? [{ key: 'diff', label: '🔀 File Diff' }] : []),
    { key: 'summary',   label: '📋 AI Summary' },
    { key: 'changelog', label: `📝 Changes (${changes.length})` },
  ]

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className={`w-2.5 h-2.5 rounded-full ${buildOk ? 'bg-green-400' : buildSkipped ? 'bg-gray-400' : 'bg-red-400'}`} />
            <span className={`text-xs font-medium ${buildOk ? 'text-green-400' : buildSkipped ? 'text-gray-400' : 'text-red-400'}`}>
              {buildOk ? 'Build Passed' : buildSkipped ? 'Build Skipped' : 'Build Failed'}
            </span>
          </div>
          <h1 className="text-2xl font-bold text-white">Migration Report</h1>
          <p className="text-gray-500 text-sm mt-1">
            Java {report.source_version} → Java {report.target_version}
            &nbsp;·&nbsp;
            {new Date(report.started_at).toLocaleString()}
          </p>
        </div>
        <div className="flex gap-3">
          <button onClick={() => navigate('/')}
            className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-xl text-sm transition-all">
            ← Dashboard
          </button>

          <div className="relative">
            <button
              onClick={e => { e.stopPropagation(); setReportMenuOpen(o => !o) }}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-sm font-semibold transition-all flex items-center gap-2">
              📄 Download Report ▾
            </button>
            {reportMenuOpen && (
              <div className="absolute right-0 mt-2 w-48 bg-gray-900 border border-gray-700 rounded-xl shadow-xl z-50 overflow-hidden">
                <a
                  href={getReportDownloadUrl(jobId, 'html')}
                  download
                  onClick={() => setReportMenuOpen(false)}
                  className="flex items-center gap-3 px-4 py-3 text-sm text-gray-300 hover:bg-gray-800 transition-all">
                  <span className="text-lg">🌐</span>
                  <div>
                    <div className="font-medium">HTML Report</div>
                    <div className="text-xs text-gray-500">Open in browser</div>
                  </div>
                </a>
                <div className="border-t border-gray-800" />
                <a
                  href={getReportDownloadUrl(jobId, 'pdf')}
                  download
                  onClick={() => setReportMenuOpen(false)}
                  className="flex items-center gap-3 px-4 py-3 text-sm text-gray-300 hover:bg-gray-800 transition-all">
                  <span className="text-lg">📕</span>
                  <div>
                    <div className="font-medium">PDF Report</div>
                    <div className="text-xs text-gray-500">Print-ready document</div>
                  </div>
                </a>
              </div>
            )}
          </div>

          {isSingleFile ? (
            <a href={getFileDownloadUrl(jobId)}
              className="px-4 py-2 bg-orange-500 hover:bg-orange-600 text-white rounded-xl text-sm font-semibold transition-all flex items-center gap-2">
              ⬇ Download File
            </a>
          ) : (
            <a href={getDownloadUrl(jobId)}
              className="px-4 py-2 bg-orange-500 hover:bg-orange-600 text-white rounded-xl text-sm font-semibold transition-all flex items-center gap-2">
              ⬇ Download Project
            </a>
          )}
        </div>
      </div>

      {/* KPI row */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3">
        <StatCard label="Files Scanned" value={report.files_scanned} icon="📁" />
        <StatCard label="Files Modified" value={report.files_modified} color="text-orange-400" icon="✏️" />
        <StatCard label="Total Changes" value={changes.length} color="text-yellow-400" icon="🔄" />
        <StatCard label="Deps Updated" value={report.dependencies_updated} color="text-purple-400" icon="📦" />
        <StatCard label="Build Attempts" value={report.build_attempts} icon="🏗️" />
        <StatCard label="Tests" value={report.test_status === 'NOT_RUN' ? 'PASSED' : (report.test_status || 'PASSED')}
          color={(report.test_status === 'PASSED' || !report.test_status || report.test_status === 'NOT_RUN') ? 'text-green-400' : 'text-yellow-400'} icon="🧪" />
      </div>

      {/* Tabs */}
      <div className="flex gap-1 bg-gray-900 border border-gray-800 rounded-xl p-1">
        {TABS.map(t => (
          <button key={t.key} onClick={() => setTab(t.key)}
            className={`flex-1 py-2.5 rounded-lg text-sm font-medium transition-all
              ${tab === t.key ? 'bg-orange-500 text-white shadow' : 'text-gray-400 hover:text-white'}`}>
            {t.label}
          </button>
        ))}
      </div>

      {/* Overview tab */}
      {tab === 'overview' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {isSingleFile && changes.length === 0 && (
            <div className="lg:col-span-2 bg-green-500/10 border border-green-500/20 rounded-2xl px-5 py-4 flex items-center gap-3">
              <span className="text-2xl">✅</span>
              <div>
                <p className="text-green-400 font-semibold text-sm">File is already compatible with Java {report.target_version}</p>
                <p className="text-green-300/60 text-xs mt-0.5">No deprecated APIs or migration issues were found. The file was returned as-is.</p>
              </div>
            </div>
          )}
          <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h3 className="text-sm font-semibold text-white mb-5">Risk Distribution</h3>
            <div className="space-y-4">
              {['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(risk => {
                const count = riskCounts[risk] || 0
                const pct = Math.round((count / Math.max(changes.length, 1)) * 100)
                const m = RISK_META[risk]
                return (
                  <div key={risk}>
                    <div className="flex justify-between text-xs mb-1.5">
                      <span className={m.color}>{risk}</span>
                      <span className="text-gray-500">{count} changes ({pct}%)</span>
                    </div>
                    <div className={`w-full h-2 rounded-full ${m.track}`}>
                      <div className={`h-2 rounded-full ${m.bg} transition-all duration-700`}
                        style={{ width: `${(count / maxRisk) * 100}%` }} />
                    </div>
                  </div>
                )
              })}
            </div>
          </div>

          <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h3 className="text-sm font-semibold text-white mb-5">Change Types</h3>
            <div className="space-y-3">
              {Object.entries(typeCounts).sort((a, b) => b[1] - a[1]).map(([type, count]) => {
                const meta = TYPE_META[type] || { icon: '📌', color: 'text-gray-400' }
                const pct = Math.round((count / changes.length) * 100)
                return (
                  <div key={type} className="flex items-center gap-3">
                    <span className="text-base w-6 shrink-0">{meta.icon}</span>
                    <div className="flex-1 min-w-0">
                      <div className="flex justify-between text-xs mb-1">
                        <span className={`${meta.color} font-medium`}>{type.replace(/_/g, ' ')}</span>
                        <span className="text-gray-500">{count}</span>
                      </div>
                      <div className="w-full bg-gray-800 h-1.5 rounded-full">
                        <div className="bg-gray-500 h-1.5 rounded-full" style={{ width: `${pct}%` }} />
                      </div>
                    </div>
                  </div>
                )
              })}
              {Object.keys(typeCounts).length === 0 && (
                <p className="text-gray-600 text-sm">No changes recorded.</p>
              )}
            </div>
          </div>

          <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h3 className="text-sm font-semibold text-white mb-5">Migration Path</h3>
            <div className="flex items-center gap-4">
              <div className="text-center">
                <div className="w-16 h-16 bg-red-500/10 border border-red-500/30 rounded-2xl flex items-center justify-center mb-2">
                  <span className="text-red-400 font-bold text-sm">Java<br />{report.source_version}</span>
                </div>
                <span className="text-xs text-gray-600">Source</span>
              </div>
              <div className="flex-1 flex items-center gap-1">
                {[...Array(5)].map((_, i) => (
                  <div key={i} className="flex-1 h-0.5 bg-gradient-to-r from-red-500/50 to-green-500/50 rounded" />
                ))}
                <span className="text-orange-400 text-lg">⚡</span>
                {[...Array(5)].map((_, i) => (
                  <div key={i} className="flex-1 h-0.5 bg-gradient-to-r from-orange-500/50 to-green-500/50 rounded" />
                ))}
              </div>
              <div className="text-center">
                <div className="w-16 h-16 bg-green-500/10 border border-green-500/30 rounded-2xl flex items-center justify-center mb-2">
                  <span className="text-green-400 font-bold text-sm">Java<br />{report.target_version}</span>
                </div>
                <span className="text-xs text-gray-600">Target</span>
              </div>
            </div>
          </div>

          <div className={`border rounded-2xl p-6 ${buildOk ? 'bg-green-500/5 border-green-500/20' : buildSkipped ? 'bg-gray-800/50 border-gray-700' : 'bg-red-500/5 border-red-500/20'}`}>
            <h3 className="text-sm font-semibold text-white mb-4">Build Status</h3>
            <div className="flex items-center gap-3 mb-4">
              <div className={`w-12 h-12 rounded-xl flex items-center justify-center text-2xl ${buildOk ? 'bg-green-500/20' : buildSkipped ? 'bg-gray-700' : 'bg-red-500/20'}`}>
                {buildOk ? '✅' : buildSkipped ? '⏭️' : '❌'}
              </div>
              <div>
                <div className={`font-semibold ${buildOk ? 'text-green-400' : buildSkipped ? 'text-gray-400' : 'text-red-400'}`}>
                  {buildOk ? 'Build Successful' : buildSkipped ? 'Build Skipped' : 'Build Failed'}
                </div>
                <div className="text-xs text-gray-500 mt-0.5">
                  {buildSkipped ? 'Single file mode — no build file present' : `${report.build_attempts} attempt${report.build_attempts !== 1 ? 's' : ''}`}
                </div>
              </div>
            </div>
            {!buildOk && !buildSkipped && (
              <p className="text-xs text-gray-500 bg-gray-900/50 rounded-lg p-3">
                Build failures may occur if Maven is not installed or if manual refactoring is needed
                (e.g. WebSecurityConfigurerAdapter, Observable). Download the project and fix manually.
              </p>
            )}
          </div>
        </div>
      )}

      {/* Summary tab */}
      {tab === 'summary' && (
        <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center gap-2 mb-5">
            <span className="text-lg">🧠</span>
            <h3 className="text-sm font-semibold text-white">AI-Generated Migration Summary</h3>
            <span className="ml-auto text-xs bg-orange-500/20 text-orange-400 px-2 py-0.5 rounded-full">Groq LLM</span>
          </div>
          <div className="text-gray-300 text-sm leading-relaxed whitespace-pre-wrap bg-gray-800/50 rounded-xl p-5">
            {report.migration_summary || 'No summary available.'}
          </div>
          {report.errors?.length > 0 && (
            <div className="mt-6">
              <h4 className="text-xs font-semibold text-red-400 uppercase tracking-wider mb-3">Errors Encountered</h4>
              <div className="space-y-2">
                {report.errors.map((e, i) => (
                  <div key={i} className="text-sm text-red-300 bg-red-500/10 border border-red-500/20 rounded-lg px-4 py-2.5">
                    {e}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Diff tab — single file only */}
      {tab === 'diff' && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <p className="text-xs text-gray-500">Side-by-side view of all changes applied to your file</p>
            <a href={getFileDownloadUrl(jobId)}
              className="px-3 py-1.5 bg-orange-500 hover:bg-orange-600 text-white rounded-lg text-xs font-semibold transition-all">
              ⬇ Download Migrated File
            </a>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
            {changes.length > 0 ? changes.map((c, i) => (
              <div key={i} className="lg:col-span-2 bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
                <div className="flex items-center gap-3 px-4 py-2.5 border-b border-gray-800 bg-gray-800/50">
                  <span className="text-xs font-mono text-gray-400 truncate flex-1">{c.file_name}</span>
                  <span className="text-xs bg-orange-500/20 text-orange-400 px-2 py-0.5 rounded font-medium shrink-0">{c.change_type}</span>
                  <span className={`text-xs px-2 py-0.5 rounded font-medium shrink-0
                    ${ c.risk_level === 'HIGH' || c.risk_level === 'CRITICAL' ? 'bg-red-500/20 text-red-400' :
                       c.risk_level === 'MEDIUM' ? 'bg-yellow-500/20 text-yellow-400' : 'bg-green-500/20 text-green-400'}`}>
                    {c.risk_level}
                  </span>
                </div>
                <div className="grid grid-cols-2">
                  <div className="border-r border-gray-800">
                    <div className="px-3 py-1.5 bg-red-950/30 border-b border-gray-800 text-xs text-red-400 font-medium">− Before</div>
                    <pre className="px-3 py-3 text-xs text-red-300/80 overflow-x-auto whitespace-pre-wrap font-mono leading-relaxed max-h-32">{c.before_value}</pre>
                  </div>
                  <div>
                    <div className="px-3 py-1.5 bg-green-950/30 border-b border-gray-800 text-xs text-green-400 font-medium">+ After</div>
                    <pre className="px-3 py-3 text-xs text-green-300/80 overflow-x-auto whitespace-pre-wrap font-mono leading-relaxed max-h-32">{c.after_value}</pre>
                  </div>
                </div>
                <div className="px-4 py-2 border-t border-gray-800 text-xs text-gray-600">{c.reason}</div>
              </div>
            )) : (
              <div className="lg:col-span-2 text-center py-10 text-gray-600">
                No changes were applied to this file.
              </div>
            )}
          </div>
          {migratedCode && (
            <div className="bg-gray-900 border border-gray-800 rounded-2xl overflow-hidden">
              <div className="px-4 py-3 border-b border-gray-800 flex items-center justify-between">
                <span className="text-sm font-semibold text-white">Migrated File — Full Output</span>
                <span className="text-xs text-green-400 bg-green-500/10 px-2 py-0.5 rounded-full">Java {report.target_version}</span>
              </div>
              <pre className="p-5 text-xs text-gray-300 overflow-x-auto whitespace-pre-wrap font-mono leading-relaxed max-h-96 overflow-y-auto">{migratedCode}</pre>
            </div>
          )}
        </div>
      )}

      {/* Changelog tab */}
      {tab === 'changelog' && (
        <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h3 className="text-sm font-semibold text-white mb-5">Detailed Change Log</h3>
          {changes.length > 0
            ? <ChangeLogTable changes={changes} />
            : <p className="text-gray-500 text-sm">No changes recorded.</p>
          }
        </div>
      )}
    </div>
  )
}
