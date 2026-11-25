const STEPS = [
  { key: 'ANALYZING',    label: 'Version Detection' },
  { key: 'ANALYZING',    label: 'Code Analysis' },
  { key: 'PLANNING',     label: 'RAG + Planning' },
  { key: 'TRANSFORMING', label: 'Code Transform' },
  { key: 'TRANSFORMING', label: 'Change Tracking' },
  { key: 'VALIDATING',   label: 'Build Validation' },
  { key: 'FIXING',       label: 'Error Resolution' },
  { key: 'VALIDATING',   label: 'Re-Validation' },
  { key: 'COMPLETED',    label: 'Report Generation' },
]

const STATUS_ORDER = ['PENDING','ANALYZING','PLANNING','TRANSFORMING','VALIDATING','FIXING','COMPLETED','FAILED']

export default function ProgressStepper({ status, progress }) {
  const statusIdx = STATUS_ORDER.indexOf(status)

  return (
    <div className="w-full">
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm text-gray-400">Overall Progress</span>
        <span className="text-sm font-semibold text-orange-400">{progress}%</span>
      </div>
      <div className="w-full bg-gray-800 rounded-full h-2 mb-6">
        <div
          className="bg-orange-500 h-2 rounded-full transition-all duration-500"
          style={{ width: `${progress}%` }}
        />
      </div>
      <div className="grid grid-cols-3 gap-2 sm:grid-cols-9">
        {STEPS.map((step, i) => {
          const stepProgress = ((i + 1) / STEPS.length) * 100
          const done = progress >= stepProgress
          const active = progress >= (i / STEPS.length) * 100 && !done
          return (
            <div key={i} className="flex flex-col items-center gap-1">
              <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold border-2 transition-all
                ${done ? 'bg-orange-500 border-orange-500 text-white' :
                  active ? 'border-orange-400 text-orange-400 bg-transparent animate-pulse' :
                  'border-gray-700 text-gray-600 bg-transparent'}`}>
                {done ? '✓' : i + 1}
              </div>
              <span className={`text-center text-xs leading-tight hidden sm:block
                ${done ? 'text-orange-400' : active ? 'text-gray-300' : 'text-gray-600'}`}>
                {step.label}
              </span>
            </div>
          )
        })}
      </div>
    </div>
  )
}
