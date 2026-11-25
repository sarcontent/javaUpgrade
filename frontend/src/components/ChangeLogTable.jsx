import { useState } from 'react'

const RISK_COLORS = {
  LOW:      'bg-green-500/20 text-green-400',
  MEDIUM:   'bg-yellow-500/20 text-yellow-400',
  HIGH:     'bg-orange-500/20 text-orange-400',
  CRITICAL: 'bg-red-500/20 text-red-400',
}

const TYPE_COLORS = {
  BUILD_CONFIG:       'bg-blue-500/20 text-blue-400',
  DEPENDENCY_UPGRADE: 'bg-purple-500/20 text-purple-400',
  DEPENDENCY_ADD:     'bg-purple-500/20 text-purple-400',
  API_REPLACEMENT:    'bg-orange-500/20 text-orange-400',
  IMPORT_MIGRATION:   'bg-cyan-500/20 text-cyan-400',
  OPENREWRITE:        'bg-green-500/20 text-green-400',
  ERROR_FIX:          'bg-red-500/20 text-red-400',
  CODE_MODERNIZATION: 'bg-emerald-500/20 text-emerald-400',
  FRAMEWORK_UPDATE:   'bg-pink-500/20 text-pink-400',
}

const TYPE_ICONS = {
  BUILD_CONFIG:       '⚙️',
  DEPENDENCY_UPGRADE: '📦',
  DEPENDENCY_ADD:     '📦',
  API_REPLACEMENT:    '🔄',
  IMPORT_MIGRATION:   '📂',
  OPENREWRITE:        '✨',
  ERROR_FIX:          '🔧',
  CODE_MODERNIZATION: '🚀',
  FRAMEWORK_UPDATE:   '🏗️',
}

// Changes with full method-level code blocks
const BLOCK_TYPES = new Set(['CODE_MODERNIZATION'])

function MethodBlock({ change, index }) {
  const [open, setOpen] = useState(index === 0)
  // Extract method name from reason or use a fallback
  const methodHint = change.reason?.split(':')[0] || change.change_type

  return (
    <div className="border border-gray-700 rounded-xl overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-3 px-4 py-3 bg-gray-800/50 hover:bg-gray-800 transition-all text-left"
      >
        <span className="text-xs font-mono text-emerald-400 font-semibold flex-1 truncate">{methodHint}</span>
        <span className={`text-xs px-2 py-0.5 rounded font-medium shrink-0 ${RISK_COLORS[change.risk_level] || ''}`}>
          {change.risk_level}
        </span>
        {change.impact && (
          <span className="text-xs text-gray-500 truncate max-w-xs hidden lg:block">{change.impact}</span>
        )}
        <span className="text-gray-500 text-xs ml-1">{open ? '▲' : '▼'}</span>
      </button>

      {open && (
        <div className="border-t border-gray-700">
          {change.impact && (
            <div className="px-4 py-2 bg-gray-900/60 border-b border-gray-700">
              <span className="text-xs text-gray-500">Business impact: </span>
              <span className="text-xs text-gray-300">{change.impact}</span>
            </div>
          )}
          <div className="grid grid-cols-1 lg:grid-cols-2">
            <div className="border-b lg:border-b-0 lg:border-r border-gray-700">
              <div className="px-3 py-2 bg-red-950/40 border-b border-gray-700">
                <span className="text-xs font-semibold text-red-400">☕ Java 8 — Before</span>
              </div>
              <pre className="px-4 py-3 text-xs text-red-200/80 font-mono leading-relaxed overflow-x-auto whitespace-pre bg-red-950/10 max-h-64 overflow-y-auto">
                {change.before_value}
              </pre>
            </div>
            <div>
              <div className="px-3 py-2 bg-green-950/40 border-b border-gray-700">
                <span className="text-xs font-semibold text-green-400">🚀 Java 21 — After</span>
              </div>
              <pre className="px-4 py-3 text-xs text-green-200/80 font-mono leading-relaxed overflow-x-auto whitespace-pre bg-green-950/10 max-h-64 overflow-y-auto">
                {change.after_value}
              </pre>
            </div>
          </div>
          <div className="px-4 py-2 border-t border-gray-700 text-xs text-gray-500">
            {change.reason}
          </div>
        </div>
      )}
    </div>
  )
}

function InlineChangesGroup({ changes }) {
  const [open, setOpen] = useState(false)

  // Group by change_type
  const byType = changes.reduce((acc, c) => {
    acc[c.change_type] = acc[c.change_type] || []
    acc[c.change_type].push(c)
    return acc
  }, {})

  return (
    <div className="border border-gray-700 rounded-xl overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-3 px-4 py-3 bg-gray-800/50 hover:bg-gray-800 transition-all text-left"
      >
        <span className="text-xs font-semibold text-gray-300 flex-1">
          {changes.length} additional {changes.length === 1 ? 'change' : 'changes'}
          <span className="text-gray-500 font-normal ml-2">
            ({Object.keys(byType).join(', ').replace(/_/g, ' ').toLowerCase()})
          </span>
        </span>
        <span className="text-gray-500 text-xs">{open ? '▲' : '▼'}</span>
      </button>

      {open && (
        <div className="border-t border-gray-700 divide-y divide-gray-800">
          {Object.entries(byType).map(([type, items]) => (
            <div key={type} className="px-4 py-3">
              <div className="flex items-center gap-2 mb-2">
                <span className="text-sm">{TYPE_ICONS[type] || '📌'}</span>
                <span className={`text-xs px-2 py-0.5 rounded font-medium ${TYPE_COLORS[type] || 'bg-gray-700 text-gray-300'}`}>
                  {type.replace(/_/g, ' ')}
                </span>
                <span className="text-xs text-gray-500">{items.length} {items.length === 1 ? 'change' : 'changes'}</span>
              </div>
              <div className="space-y-2 ml-6">
                {items.map((c, i) => (
                  <div key={i} className="grid grid-cols-1 lg:grid-cols-2 gap-2 text-xs">
                    <div className="bg-red-950/20 border border-red-900/20 rounded px-3 py-1.5 font-mono text-red-300/80 truncate">
                      {c.before_value}
                    </div>
                    <div className="bg-green-950/20 border border-green-900/20 rounded px-3 py-1.5 font-mono text-green-300/80 truncate">
                      {c.after_value}
                    </div>
                    <div className="lg:col-span-2 text-gray-500">{c.reason}</div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function FileCard({ fileName, changes }) {
  const [open, setOpen] = useState(true)

  const blockChanges = changes.filter(c => BLOCK_TYPES.has(c.change_type))
  const inlineChanges = changes.filter(c => !BLOCK_TYPES.has(c.change_type))

  const highestRisk = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].find(r => changes.some(c => c.risk_level === r)) || 'LOW'
  const typeSet = [...new Set(changes.map(c => c.change_type))]

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-2xl overflow-hidden">
      {/* File header */}
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-4 px-6 py-4 hover:bg-gray-800/40 transition-all text-left"
      >
        <span className="text-lg">📄</span>
        <div className="flex-1 min-w-0">
          <div className="flex items-baseline gap-2 flex-wrap">
            <span className="text-sm font-bold text-white font-mono">
              {fileName.includes('/') || fileName.includes('\\') ? fileName.split(/[\/\\]/).pop() : fileName}
            </span>
            {(fileName.includes('/') || fileName.includes('\\')) && (
              <span className="text-xs text-gray-500 font-mono">
                ({fileName.replace(/\\/g, '/')})
              </span>
            )}
          </div>
          <div className="flex items-center gap-2 mt-1 flex-wrap">
            {typeSet.map(t => (
              <span key={t} className={`text-xs px-2 py-0.5 rounded font-medium ${TYPE_COLORS[t] || 'bg-gray-700 text-gray-300'}`}>
                {TYPE_ICONS[t] || '📌'} {t.replace(/_/g, ' ')}
              </span>
            ))}
          </div>
        </div>
        <div className="flex items-center gap-4 shrink-0">
          <div className="text-center">
            <div className="text-lg font-bold text-orange-400">{changes.length}</div>
            <div className="text-xs text-gray-600">changes</div>
          </div>
          {blockChanges.length > 0 && (
            <div className="text-center">
              <div className="text-lg font-bold text-emerald-400">{blockChanges.length}</div>
              <div className="text-xs text-gray-600">modernized</div>
            </div>
          )}
          <span className={`text-xs px-2 py-0.5 rounded font-medium ${RISK_COLORS[highestRisk]}`}>
            {highestRisk}
          </span>
          <span className="text-gray-500 text-sm">{open ? '▲' : '▼'}</span>
        </div>
      </button>

      {open && (
        <div className="border-t border-gray-800 px-6 py-4 space-y-3">
          {/* Full code block changes first */}
          {blockChanges.map((c, i) => (
            <MethodBlock key={i} change={c} index={i} />
          ))}
          {/* Grouped inline changes after */}
          {inlineChanges.length > 0 && (
            <InlineChangesGroup changes={inlineChanges} />
          )}
        </div>
      )}
    </div>
  )
}

export default function ChangeLogTable({ changes }) {
  const [filter, setFilter] = useState('ALL')

  const types = ['ALL', ...new Set(changes.map(c => c.change_type))]
  const filtered = filter === 'ALL' ? changes : changes.filter(c => c.change_type === filter)

  // Batch changes by normalized canonical full path so updates for the same file are never duplicated
  const byFile = filtered.reduce((acc, c) => {
    const rawPath = (c.file_path || c.file_name || c.file || '').replace(/\\/g, '/')
    const base = rawPath.includes('/') ? rawPath.split('/').pop() : rawPath

    let targetKey = Object.keys(acc).find(k => k === rawPath || (base && (k.endsWith('/' + base) || k === base)))
    if (!targetKey) {
      targetKey = rawPath
    } else if (rawPath.includes('/') && !targetKey.includes('/')) {
      const existing = acc[targetKey]
      delete acc[targetKey]
      targetKey = rawPath
      acc[targetKey] = existing
    }
    acc[targetKey] = acc[targetKey] || []
    acc[targetKey].push(c)
    return acc
  }, {})

  // Sort: 10 modernisation examples first, then curated services, then rest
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
  const sortedFiles = Object.keys(byFile).sort((a, b) => {
    const ai = priorityIndex(a), bi = priorityIndex(b)
    if (ai !== bi) return ai - bi
    return a.localeCompare(b)
  })

  return (
    <div>
      {/* Filter bar */}
      <div className="flex gap-2 flex-wrap mb-4">
        {types.map(t => (
          <button key={t} onClick={() => setFilter(t)}
            className={`px-3 py-1 rounded-full text-xs font-medium transition-all
              ${filter === t ? 'bg-orange-500 text-white' : 'bg-gray-800 text-gray-400 hover:bg-gray-700'}`}>
            {t.replace(/_/g, ' ')}
          </button>
        ))}
      </div>

      <div className="text-sm text-gray-500 mb-4">
        {sortedFiles.length} {sortedFiles.length === 1 ? 'file' : 'files'} · {filtered.length} total changes
      </div>

      <div className="space-y-4">
        {sortedFiles.map(fileName => (
          <FileCard key={fileName} fileName={fileName} changes={byFile[fileName]} />
        ))}
      </div>
    </div>
  )
}
