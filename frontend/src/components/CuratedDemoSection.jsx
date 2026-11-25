import { useState } from 'react'

function MethodCard({ method, defaultOpen = false }) {
  const [open, setOpen] = useState(defaultOpen)
  return (
    <div className="border border-gray-700 rounded-xl overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-3 px-4 py-3 bg-gray-800/60 hover:bg-gray-800 transition-all text-left"
      >
        <span className="text-xs font-mono text-orange-400 font-semibold">{method.method_name}()</span>
        <span className="text-xs text-gray-400 flex-1 truncate">{method.description}</span>
        <span className={`text-xs px-2 py-0.5 rounded-full font-medium shrink-0 ${
          method.behavior_preserved
            ? 'bg-green-500/20 text-green-400'
            : 'bg-yellow-500/20 text-yellow-400'
        }`}>
          {method.behavior_preserved ? '✓ Behavior preserved' : '⚠ Intentional change'}
        </span>
        <span className="text-gray-500 text-xs ml-1">{open ? '▲' : '▼'}</span>
      </button>

      {open && (
        <div className="border-t border-gray-700">
          <div className="px-4 py-3 bg-gray-900/50 space-y-1">
            <p className="text-xs text-gray-400">
              <span className="text-gray-500">Modernization: </span>{method.modernization}
            </p>
            <p className="text-xs text-gray-400">
              <span className="text-gray-500">Business impact: </span>{method.business_impact}
            </p>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2">
            <div className="border-r border-gray-700">
              <div className="px-3 py-2 bg-red-950/40 border-b border-gray-700 flex items-center gap-2">
                <span className="text-xs font-semibold text-red-400">☕ Java 8 — Before</span>
              </div>
              <pre className="px-4 py-3 text-xs text-red-200/80 font-mono leading-relaxed overflow-x-auto whitespace-pre bg-red-950/10 max-h-72 overflow-y-auto">
                {method.java8}
              </pre>
            </div>
            <div>
              <div className="px-3 py-2 bg-green-950/40 border-b border-gray-700 flex items-center gap-2">
                <span className="text-xs font-semibold text-green-400">🚀 Java 21 — After</span>
              </div>
              <pre className="px-4 py-3 text-xs text-green-200/80 font-mono leading-relaxed overflow-x-auto whitespace-pre bg-green-950/10 max-h-72 overflow-y-auto">
                {method.java21}
              </pre>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function ServiceCard({ service }) {
  const [open, setOpen] = useState(true)
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-2xl overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-4 px-6 py-4 hover:bg-gray-800/40 transition-all text-left"
      >
        <span className="text-lg">📄</span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-3 flex-wrap">
            <span className="text-sm font-bold text-white font-mono">{service.service_name}</span>
            <span className="text-xs bg-gray-800 text-gray-400 px-2 py-0.5 rounded font-mono">
              {service.file_path}
            </span>
          </div>
          <p className="text-xs text-gray-500 mt-0.5 truncate">{service.description}</p>
        </div>
        <div className="flex items-center gap-4 shrink-0">
          <div className="text-center">
            <div className="text-lg font-bold text-orange-400">{service.methods.length}</div>
            <div className="text-xs text-gray-600">methods</div>
          </div>
          <div className="text-center">
            <div className="text-lg font-bold text-green-400">
              {service.methods.filter(m => m.behavior_preserved).length}
            </div>
            <div className="text-xs text-gray-600">preserved</div>
          </div>
          <span className="text-gray-500 text-sm">{open ? '▲' : '▼'}</span>
        </div>
      </button>

      {open && (
        <div className="border-t border-gray-800 px-6 py-4 space-y-3">
          {service.methods.map((method, i) => (
            <MethodCard key={method.method_name} method={method} defaultOpen={i === 0} />
          ))}
        </div>
      )}
    </div>
  )
}

export default function CuratedDemoSection({ examples, loading, error }) {
  if (loading) return (
    <div className="flex items-center justify-center py-16 text-gray-500 text-sm gap-3">
      <span className="text-2xl animate-spin">⟳</span> Loading curated examples…
    </div>
  )
  if (error) return (
    <div className="bg-red-500/10 border border-red-500/30 rounded-2xl p-6 text-red-400 text-sm">{error}</div>
  )
  if (!examples?.length) return (
    <div className="text-gray-500 text-sm text-center py-10">No curated examples available.</div>
  )
  return (
    <div className="space-y-4">
      <div className="bg-blue-500/10 border border-blue-500/20 rounded-xl px-5 py-3 flex items-start gap-3">
        <span className="text-blue-400 text-lg shrink-0">ℹ️</span>
        <div>
          <p className="text-blue-300 text-sm font-semibold">Curated Demo Examples</p>
          <p className="text-blue-300/60 text-xs mt-0.5">
            These are hand-authored, verified Java 8 → Java 21 implementations used to demonstrate
            migration capabilities. They are <strong>not</strong> extracted from your uploaded project.
          </p>
        </div>
      </div>
      {examples.map(service => (
        <ServiceCard key={service.service_name} service={service} />
      ))}
    </div>
  )
}
