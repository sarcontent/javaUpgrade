import { useEffect, useState, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { getStatus, submitReview } from '../api'

const STEPS = [
  { key: 'ANALYZING',    n: 1, label: 'Version Detection',  icon: '🔍', desc: 'Detecting Java version, build tool, frameworks' },
  { key: 'ANALYZING',    n: 2, label: 'Code Analysis',       icon: '🧪', desc: 'Scanning for deprecated APIs and removed modules' },
  { key: 'PLANNING',     n: 3, label: 'RAG Retrieval',       icon: '📚', desc: 'Fetching migration knowledge from FAISS index' },
  { key: 'PLANNING',     n: 4, label: 'AI Planning',         icon: '🧠', desc: 'LLM generating structured migration plan' },
  { key: 'TRANSFORMING', n: 5, label: 'Code Transform',      icon: '⚡', desc: 'Applying OpenRewrite + rule-based transforms' },
  { key: 'TRANSFORMING', n: 6, label: 'Change Tracking',     icon: '📝', desc: 'Recording every change with before/after/risk' },
  { key: 'VALIDATING',   n: 7, label: 'Build Validation',    icon: '🏗️', desc: 'Running Maven/Gradle build and tests' },
  { key: 'FIXING',       n: 8, label: 'Error Resolution',    icon: '🔧', desc: 'AI analyzing failures and applying fixes' },
  { key: 'COMPLETED',    n: 9, label: 'Report Generation',   icon: '📋', desc: 'LLM writing migration summary and changelog' },
]

const STATUS_ORDER = ['PENDING', 'ANALYZING', 'PLANNING', 'TRANSFORMING', 'VALIDATING', 'FIXING', 'COMPLETED', 'FAILED']

function getStepState(stepIdx, progress) {
  const stepProgress = ((stepIdx + 1) / STEPS.length) * 100
  const prevProgress = (stepIdx / STEPS.length) * 100
  if (progress >= stepProgress) return 'done'
  if (progress >= prevProgress) return 'active'
  return 'pending'
}

function updateHistory(jobId, updates) {
  try {
    const history = JSON.parse(localStorage.getItem('migration_history') || '[]')
    const idx = history.findIndex(h => h.jobId === jobId)
    if (idx >= 0) history[idx] = { ...history[idx], ...updates }
    localStorage.setItem('migration_history', JSON.stringify(history))
  } catch { }
}

export default function MigrationStatus() {
  const { jobId } = useParams()
  const navigate = useNavigate()
  const [job, setJob] = useState(null)
  const [logs, setLogs] = useState([])
  const [error, setError] = useState('')
  const [openFiles, setOpenFiles] = useState({})
  const [reviewLoading, setReviewLoading] = useState(null) // 'approve' | 'reject' | null
  const logsEndRef = useRef(null)
  const prevStep = useRef('')

  const toggleFile = fileName => setOpenFiles(prev => ({ ...prev, [fileName]: !prev[fileName] }))

  useEffect(() => {
    let interval
    const poll = async () => {
      try {
        const res = await getStatus(jobId)
        const data = res.data
        setJob(data)

        // Append to live log when step changes
        if (data.current_step && data.current_step !== prevStep.current) {
          prevStep.current = data.current_step
          setLogs(l => [...l, { time: new Date().toLocaleTimeString(), msg: data.current_step, status: data.status }])
        }

        const s = data.status?.toUpperCase()
        if (['COMPLETED', 'FAILED'].includes(s)) {
          clearInterval(interval)
          updateHistory(jobId, { status: s, report: !!data.report, sourceVersion: data.source_version })
          if (data.report) setTimeout(() => navigate(`/report/${jobId}`), 1800)
        }
        // keep polling during AWAITING_REVIEW so UI stays live
      } catch {
        setError('Failed to fetch job status')
      }
    }
    poll()
    interval = setInterval(poll, 2000)
    return () => clearInterval(interval)
  }, [jobId])

  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs])

  if (error) return (
    <div className="p-6 max-w-xl mx-auto text-center">
      <div className="bg-red-500/10 border border-red-500/30 rounded-2xl p-8 text-red-400">{error}</div>
    </div>
  )

  if (!job) return (
    <div className="p-6 flex items-center justify-center h-64">
      <div className="text-center">
        <div className="text-4xl animate-spin mb-4">⟳</div>
        <p className="text-gray-500 text-sm">Connecting to migration agent...</p>
      </div>
    </div>
  )

  const isFinished = ['COMPLETED', 'FAILED'].includes(job.status?.toUpperCase())
  const isFailed = job.status?.toUpperCase() === 'FAILED'
  const isAwaiting = job.status?.toUpperCase() === 'AWAITING_REVIEW'
  const review = job.review_data

  const handleReview = async decision => {
    if (reviewLoading) return          // prevent double-click
    setReviewLoading(decision)
    try { await submitReview(jobId, decision) } catch {}
    // keep spinner until status polling clears AWAITING_REVIEW
  }

  return (
    <div className="p-6 max-w-5xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Migration Running</h1>
          <p className="text-gray-500 text-sm mt-1">Job <span className="font-mono text-gray-400">{jobId.slice(0, 12)}...</span></p>
        </div>
        <div className="flex items-center gap-3">
          {!isFinished && (
            <div className="flex items-center gap-2 px-3 py-1.5 bg-orange-500/10 border border-orange-500/30 rounded-full">
              <span className="w-2 h-2 bg-orange-400 rounded-full animate-pulse" />
              <span className="text-xs text-orange-400 font-medium">Live</span>
            </div>
          )}
          <span className={`text-sm font-semibold px-3 py-1.5 rounded-full
            ${job.status?.toUpperCase() === 'COMPLETED' ? 'bg-green-500/15 text-green-400' :
              job.status?.toUpperCase() === 'FAILED' ? 'bg-red-500/15 text-red-400' :
              job.status?.toUpperCase() === 'AWAITING_REVIEW' ? 'bg-yellow-500/15 text-yellow-400' :
              'bg-blue-500/15 text-blue-400'}`}>
            {job.status}
          </span>
        </div>
      </div>

      {/* Progress bar */}
      <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
        <div className="flex justify-between items-center mb-3">
          <span className="text-sm text-gray-400">Overall Progress</span>
          <span className="text-lg font-bold text-orange-400">{job.progress}%</span>
        </div>
        <div className="w-full bg-gray-800 rounded-full h-3 mb-2">
          <div className={`h-3 rounded-full transition-all duration-700 ${isFailed ? 'bg-red-500' : 'bg-gradient-to-r from-orange-500 to-orange-400'}`}
            style={{ width: `${job.progress}%` }} />
        </div>
        <p className="text-sm text-gray-400 mt-3">
          <span className="text-gray-600">Current: </span>{job.current_step}
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Step cards */}
        <div className="lg:col-span-2">
          <div className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Pipeline Steps</div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {STEPS.map((step, i) => {
              const state = getStepState(i, job.progress)
              return (
                <div key={i} className={`rounded-xl border p-4 transition-all
                  ${state === 'done' ? 'bg-green-500/5 border-green-500/20' :
                    state === 'active' ? 'bg-orange-500/5 border-orange-500/30 shadow-sm shadow-orange-500/10' :
                    'bg-gray-900 border-gray-800'}`}>
                  <div className="flex items-center gap-3 mb-1.5">
                    <div className={`w-7 h-7 rounded-lg flex items-center justify-center text-xs font-bold shrink-0
                      ${state === 'done' ? 'bg-green-500 text-white' :
                        state === 'active' ? 'bg-orange-500 text-white animate-pulse' :
                        'bg-gray-800 text-gray-600'}`}>
                      {state === 'done' ? '✓' : step.n}
                    </div>
                    <span className={`text-sm font-medium
                      ${state === 'done' ? 'text-green-400' :
                        state === 'active' ? 'text-orange-400' : 'text-gray-600'}`}>
                      {step.label}
                    </span>
                    <span className="ml-auto text-base">{step.icon}</span>
                  </div>
                  <p className={`text-xs leading-relaxed pl-10
                    ${state === 'pending' ? 'text-gray-700' : 'text-gray-500'}`}>
                    {step.desc}
                  </p>
                </div>
              )
            })}
          </div>
        </div>

        {/* Live log */}
        <div className="lg:col-span-1">
          <div className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Live Log</div>
          <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4 h-96 overflow-y-auto font-mono">
            {logs.length === 0 ? (
              <p className="text-gray-700 text-xs">Waiting for agent...</p>
            ) : (
              logs.map((log, i) => (
                <div key={i} className="mb-2">
                  <span className="text-gray-600 text-xs">[{log.time}] </span>
                  <span className="text-green-400 text-xs">{log.msg}</span>
                </div>
              ))
            )}
            <div ref={logsEndRef} />
          </div>
        </div>
      </div>

      {/* HITL Review Panel */}
      {isAwaiting && review && (
        <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-3">
            <span className="text-2xl">👤</span>
            <div>
              <p className="text-yellow-400 font-semibold text-base">Human Review Required</p>
              <p className="text-yellow-300/70 text-sm mt-0.5">{review.message}</p>
            </div>
          </div>

          {/* post_transform: show changes grouped by file */}
          {review.checkpoint === 'post_transform' && review.changes_summary?.length > 0 && (() => {
            const byFile = review.changes_summary.reduce((acc, c) => {
              const fullPath = (c.file_path || c.file || c.file_name || '').replace(/\\/g, '/')
              const base = fullPath.includes('/') ? fullPath.split('/').pop() : fullPath

              let targetKey = Object.keys(acc).find(k => k === fullPath || (base && (k.endsWith('/' + base) || k === base)))
              if (!targetKey) {
                targetKey = fullPath
              } else if (fullPath.includes('/') && !targetKey.includes('/')) {
                const existing = acc[targetKey]
                delete acc[targetKey]
                targetKey = fullPath
                acc[targetKey] = existing
              }
              acc[targetKey] = acc[targetKey] || []
              acc[targetKey].push(c)
              return acc
            }, {})
            const PRIORITY = [
              'DiscountService.java',
              'CustomerRequest.java',
              'PaymentProcessingService.java',
              'TaxService.java',
              'OrderExpiryService.java',
              'CustomerBatchService.java',
              'PaymentGatewayService.java',
              'InventoryService.java',
              'InvoiceService.java',
              'OrderRepository.java',
              'UserService.java',
              'PaymentService.java',
              'OrderService.java',
              'CustomerService.java',
            ]
            const priorityIndex = f => {
              const idx = PRIORITY.findIndex(p => f === p || f.endsWith('/' + p) || f.endsWith('\\' + p))
              return idx === -1 ? Infinity : idx
            }
            const sorted = Object.keys(byFile).sort((a, b) => {
              const ai = priorityIndex(a), bi = priorityIndex(b)
              if (ai !== bi) return ai - bi
              return a.localeCompare(b)
            })
            return (
              <div className="space-y-2">
                {sorted.map(fileName => {
                  const fileChanges = byFile[fileName]
                  const highestRisk = ['CRITICAL','HIGH','MEDIUM','LOW'].find(r => fileChanges.some(c => c.risk === r)) || 'LOW'
                  const riskColor = highestRisk === 'CRITICAL' || highestRisk === 'HIGH' ? 'text-red-400 bg-red-500/20'
                    : highestRisk === 'MEDIUM' ? 'text-yellow-400 bg-yellow-500/20' : 'text-green-400 bg-green-500/20'
                  const isOpen = !!openFiles[fileName]
                  return (
                    <div key={fileName} className="bg-gray-900 border border-gray-700 rounded-xl overflow-hidden">
                      {/* Clickable file header (dropdown toggle) */}
                      <button
                        onClick={() => toggleFile(fileName)}
                        className="w-full flex items-center gap-3 px-4 py-3 bg-gray-800/60 hover:bg-gray-800 transition-colors text-left"
                      >
                        <span className="text-base">📄</span>
                        <div className="flex-1 min-w-0">
                          <div className="flex items-baseline gap-2 flex-wrap">
                            <span className="text-sm font-bold text-white font-mono">
                              {(fileChanges[0]?.file_path || fileName).includes('/') ? (fileChanges[0]?.file_path || fileName).split('/').pop() : fileName}
                            </span>
                            <span className="text-xs text-gray-400 font-mono">
                              ({fileChanges[0]?.file_path || fileName})
                            </span>
                          </div>
                        </div>
                        <span className="text-xs text-gray-400">{fileChanges.length} {fileChanges.length === 1 ? 'change' : 'changes'}</span>
                        <span className={`text-xs px-2 py-0.5 rounded font-medium ${riskColor}`}>{highestRisk}</span>
                        <span className={`text-gray-400 text-xs ml-2 transition-transform duration-200 ${isOpen ? 'rotate-180' : ''}`}>▼</span>
                      </button>
                      {/* Collapsible changes list */}
                      {isOpen && (
                        <div className="divide-y divide-gray-800">
                          {fileChanges.map((c, i) => (
                            <div key={i} className="px-4 py-3 flex items-start gap-3">
                              <span className="text-xs font-mono text-gray-500 bg-gray-800 px-2 py-0.5 rounded shrink-0 mt-0.5">
                                {c.line_number > 0 ? `L${c.line_number}` : 'L?'}
                              </span>
                              <div className="flex-1 min-w-0">
                                <div className="flex items-center gap-2 flex-wrap mb-1">
                                  {c.method_name && (
                                    <span className="text-xs font-mono text-orange-400 font-semibold">{c.method_name}()</span>
                                  )}
                                  <span className={`text-xs px-2 py-0.5 rounded font-medium
                                    ${c.type === 'CODE_MODERNIZATION' ? 'bg-emerald-500/20 text-emerald-400' :
                                      c.type === 'API_REPLACEMENT' ? 'bg-orange-500/20 text-orange-400' :
                                      c.type === 'IMPORT_MIGRATION' ? 'bg-cyan-500/20 text-cyan-400' :
                                      c.type === 'FRAMEWORK_UPDATE' ? 'bg-pink-500/20 text-pink-400' :
                                      'bg-gray-700 text-gray-300'}`}>
                                    {c.type?.replace(/_/g, ' ')}
                                  </span>
                                </div>
                                <p className="text-xs text-gray-400 leading-relaxed">{c.reason}</p>
                              </div>
                              <span className={`text-xs px-2 py-0.5 rounded font-medium shrink-0
                                ${c.risk === 'HIGH' || c.risk === 'CRITICAL' ? 'bg-red-500/20 text-red-400' :
                                  c.risk === 'MEDIUM' ? 'bg-yellow-500/20 text-yellow-400' : 'bg-green-500/20 text-green-400'}`}>
                                {c.risk}
                              </span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            )
          })()}

          {/* build_failed / build_passed: show build output */}
          {review.build_output && (
            <div className="bg-gray-900 rounded-xl overflow-hidden">
              <div className="text-xs font-semibold text-gray-400 px-4 py-2 border-b border-gray-800">Build Output</div>
              <pre className="p-4 text-xs text-gray-400 font-mono max-h-48 overflow-y-auto whitespace-pre-wrap">{review.build_output}</pre>
            </div>
          )}

          {/* smoke test result — hidden */}
          {/* {review.smoke_test?.ran && (
            <div className={`rounded-xl px-4 py-3 flex items-center gap-3
              ${review.smoke_test.success ? 'bg-green-500/10 border border-green-500/20' : 'bg-orange-500/10 border border-orange-500/20'}`}>
              <span className="text-xl">{review.smoke_test.success ? '✅' : '⚠️'}</span>
              <div>
                <p className={`text-sm font-medium ${review.smoke_test.success ? 'text-green-400' : 'text-orange-400'}`}>
                  Smoke Test {review.smoke_test.success ? 'Passed' : 'Failed / Inconclusive'}
                </p>
                <pre className="text-xs text-gray-500 mt-1 whitespace-pre-wrap max-h-24 overflow-y-auto">{review.smoke_test.output?.slice(0, 400)}</pre>
              </div>
            </div>
          )} */}

          <div className="flex gap-3 pt-1">
            <button onClick={() => handleReview('approve')} disabled={!!reviewLoading}
              className="flex-1 py-3 bg-green-500 hover:bg-green-600 disabled:bg-green-700 disabled:opacity-70 text-white font-semibold rounded-xl text-sm transition-all flex items-center justify-center gap-2">
              {reviewLoading === 'approve'
                ? <><span className="inline-block w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" /> Processing…</>
                : <>✅ Approve &amp; Continue</>}
            </button>
            <button onClick={() => handleReview('reject')} disabled={!!reviewLoading}
              className="flex-1 py-3 bg-red-500/20 hover:bg-red-500/30 disabled:opacity-50 text-red-400 font-semibold rounded-xl text-sm transition-all flex items-center justify-center gap-2">
              {reviewLoading === 'reject'
                ? <><span className="inline-block w-4 h-4 border-2 border-red-400 border-t-transparent rounded-full animate-spin" /> Stopping…</>
                : <>❌ Reject &amp; Stop</>}
            </button>
          </div>
        </div>
      )}

      {/* Completion / failure banners */}
      {job.status?.toUpperCase() === 'COMPLETED' && (
        <div className="bg-green-500/10 border border-green-500/30 rounded-2xl p-6 flex items-center justify-between">
          <div>
            <p className="text-green-400 font-semibold text-lg">Migration Complete!</p>
            <p className="text-green-300/70 text-sm mt-0.5">Redirecting to report in a moment...</p>
          </div>
          <button onClick={() => navigate(`/report/${jobId}`)}
            className="px-5 py-2.5 bg-orange-500 hover:bg-orange-600 text-white rounded-xl text-sm font-semibold transition-all">
            View Report →
          </button>
        </div>
      )}

      {job.status?.toUpperCase() === 'FAILED' && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-2xl p-6">
          <p className="text-red-400 font-semibold mb-1">Migration Failed</p>
          <p className="text-red-300/70 text-sm mb-4">{job.error || 'An unexpected error occurred'}</p>
          <div className="flex gap-3">
            <button onClick={() => navigate('/')}
              className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-xl text-sm transition-all">
              ← Dashboard
            </button>
            <button onClick={() => navigate('/migrate')}
              className="px-4 py-2 bg-orange-500/20 hover:bg-orange-500/30 text-orange-400 rounded-xl text-sm transition-all">
              Try Again
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
