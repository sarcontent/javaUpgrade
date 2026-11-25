import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import FileUpload from '../components/FileUpload'
import { uploadProject, migrateGit, uploadSingleFile } from '../api'

function FullScreenLoader({ mode, targetVersion }) {
  const label = mode === 'file'
    ? `Migrating file to Java ${targetVersion}…`
    : `Migrating project to Java ${targetVersion}…`
  return (
    <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-black/80 backdrop-blur-sm">
      <div className="flex flex-col items-center gap-6">
        {/* Spinning ring */}
        <div className="relative w-24 h-24">
          <div className="absolute inset-0 rounded-full border-4 border-white/10" />
          <div className="absolute inset-0 rounded-full border-4 border-t-white border-r-transparent border-b-transparent border-l-transparent animate-spin" />
          <div className="absolute inset-0 flex items-center justify-center text-3xl">⚡</div>
        </div>
        {/* Text */}
        <div className="text-center space-y-2">
          <p className="text-white text-xl font-bold tracking-wide">{label}</p>
          <p className="text-white/60 text-sm">AI agents are analysing your code</p>
          <p className="text-white/40 text-xs">This may take 30 – 90 seconds</p>
        </div>
        {/* Animated dots */}
        <div className="flex gap-2">
          {[0, 1, 2].map(i => (
            <span key={i} className="w-2 h-2 bg-white rounded-full animate-bounce"
              style={{ animationDelay: `${i * 0.15}s` }} />
          ))}
        </div>
      </div>
    </div>
  )
}

const MODES = [
  { key: 'zip',  icon: '📦', label: 'Upload ZIP' },
  { key: 'file', icon: '📄', label: 'Single File' },
  { key: 'git',  icon: '🔗', label: 'Git Repo' },
]

const JAVA_VERSIONS = [
  { v: '11', label: 'Java 11', desc: 'LTS · Sep 2018', color: 'border-blue-500/50 text-blue-400 bg-blue-500/5' },
  { v: '17', label: 'Java 17', desc: 'LTS · Sep 2021', color: 'border-purple-500/50 text-purple-400 bg-purple-500/5' },
  { v: '21', label: 'Java 21', desc: 'LTS · Sep 2023', color: 'border-orange-500/50 text-orange-400 bg-orange-500/5' },
]

const WHAT_GETS_FIXED = [
  { icon: '📦', text: 'pom.xml / build.gradle version upgrade' },
  { icon: '🔄', text: 'javax.* → jakarta.* namespace migration' },
  { icon: '🧪', text: 'JUnit 4 → JUnit 5 (imports + annotations)' },
  { icon: '🔐', text: 'Spring Security 6 (WebSecurityConfigurerAdapter removed)' },
  { icon: '📝', text: 'Deprecated boxing constructors (new Integer → valueOf)' },
  { icon: '🔑', text: 'sun.misc.BASE64 → java.util.Base64' },
  { icon: '⚙️', text: 'Runtime.exec() → ProcessBuilder' },
  { icon: '🗑️', text: 'finalize() deprecation warnings' },
  { icon: '📡', text: 'Observable/Observer → PropertyChangeSupport' },
  { icon: '🚀', text: 'Spring Boot 2.x → 3.2.5 upgrade' },
]

function SingleFileUpload({ onFile }) {
  const [dragging, setDragging] = useState(false)
  const [fileName, setFileName] = useState(null)
  const [preview, setPreview] = useState('')

  const handle = file => {
    if (!file) return
    if (!file.name.endsWith('.java') && !file.name.endsWith('.txt')) return
    setFileName(file.name)
    onFile(file)
    const reader = new FileReader()
    reader.onload = e => setPreview(e.target.result?.slice(0, 800) || '')
    reader.readAsText(file)
  }

  return (
    <div className="space-y-3">
      <div
        className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all
          ${dragging ? 'border-orange-400 bg-orange-500/10' : 'border-gray-700 hover:border-gray-500 bg-gray-900'}`}
        onClick={() => document.getElementById('single-file-input').click()}
        onDragOver={e => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={e => { e.preventDefault(); setDragging(false); handle(e.dataTransfer.files[0]) }}>
        <input id="single-file-input" type="file" accept=".java,.txt" className="hidden"
          onChange={e => handle(e.target.files[0])} />
        <div className="text-3xl mb-2">{fileName ? '📄' : '☕'}</div>
        {fileName ? (
          <p className="text-orange-400 font-medium text-sm">{fileName}</p>
        ) : (
          <>
            <p className="text-gray-300 font-medium text-sm">Drop a .java or .txt file here</p>
            <p className="text-gray-600 text-xs mt-1">Single file migration — get the updated file back directly</p>
          </>
        )}
      </div>
      {preview && (
        <div className="bg-gray-800 rounded-xl p-3">
          <div className="text-xs text-gray-500 mb-2">Preview</div>
          <pre className="text-xs text-gray-400 overflow-x-auto whitespace-pre-wrap max-h-36 overflow-y-auto leading-relaxed font-mono">
            {preview}{preview.length >= 800 ? '\n...' : ''}
          </pre>
        </div>
      )}
    </div>
  )
}

function saveToHistory(jobId, fileName, targetVersion) {
  try {
    const history = JSON.parse(localStorage.getItem('migration_history') || '[]')
    history.push({ jobId, fileName, targetVersion, status: 'RUNNING', startedAt: new Date().toISOString() })
    localStorage.setItem('migration_history', JSON.stringify(history.slice(-20)))
  } catch { }
}

export default function Home() {
  const navigate = useNavigate()
  const [mode, setMode] = useState('zip')
  const [file, setFile] = useState(null)
  const [singleFile, setSingleFile] = useState(null)
  const [gitUrl, setGitUrl] = useState('')
  const [targetVersion, setTargetVersion] = useState('21')
  const [loading, setLoading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [error, setError] = useState('')

  const handleSubmit = async e => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      let res
      if (mode === 'zip') {
        if (!file) { setError('Please select a ZIP file'); setLoading(false); return }
        res = await uploadProject(file, targetVersion, setUploadProgress)
        saveToHistory(res.data.job_id, file.name, targetVersion)
      } else if (mode === 'file') {
        if (!singleFile) { setError('Please select a .java or .txt file'); setLoading(false); return }
        res = await uploadSingleFile(singleFile, targetVersion)
        saveToHistory(res.data.job_id, singleFile.name, targetVersion)
      } else {
        if (!gitUrl) { setError('Please enter a Git URL'); setLoading(false); return }
        res = await migrateGit(gitUrl, targetVersion)
        saveToHistory(res.data.job_id, gitUrl, targetVersion)
      }
      navigate(`/status/${res.data.job_id}`)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to start migration')
      setLoading(false)
    }
  }

  return (
    <div className="p-6 max-w-6xl mx-auto">
      {/* Full-screen loading overlay */}
      {loading && <FullScreenLoader mode={mode} targetVersion={targetVersion} />}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white">New Migration</h1>
        <p className="text-gray-500 text-sm mt-1">Upload your Java project and select a target version to begin</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Left: Form */}
        <div className="lg:col-span-3 space-y-5">
          {/* Source toggle */}
          <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <div className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-4">Project Source</div>
            <div className="flex bg-gray-800 rounded-xl p-1 mb-5">
              {MODES.map(m => (
                <button key={m.key} onClick={() => setMode(m.key)}
                  className={`flex-1 py-2.5 rounded-lg text-xs font-medium transition-all
                    ${mode === m.key ? 'bg-orange-500 text-white shadow' : 'text-gray-400 hover:text-white'}`}>
                  {m.icon} {m.label}
                </button>
              ))}
            </div>

            {mode === 'zip' && <FileUpload onFile={setFile} />}
            {mode === 'file' && <SingleFileUpload onFile={setSingleFile} />}
            {mode === 'git' && (
              <div>
                <label className="block text-xs text-gray-400 mb-2">Repository URL</label>
                <input type="url" value={gitUrl} onChange={e => setGitUrl(e.target.value)}
                  placeholder="https://github.com/org/java-project.git"
                  className="w-full bg-gray-800 border border-gray-700 rounded-xl px-4 py-3 text-white placeholder-gray-600 focus:outline-none focus:border-orange-500 text-sm" />
              </div>
            )}

            {/* Single file info banner */}
            {mode === 'file' && (
              <div className="mt-4 bg-blue-500/10 border border-blue-500/20 rounded-xl px-4 py-3 flex items-start gap-2">
                <span className="text-blue-400 text-sm shrink-0">ℹ</span>
                <p className="text-xs text-blue-300/80 leading-relaxed">
                  Single file mode applies all source-level transforms (deprecated APIs, imports, JUnit 4→5, etc.)
                  and returns the updated file directly. No build validation is run.
                </p>
              </div>
            )}
          </div>

          {/* Target version */}
          <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <div className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-4">Target Java Version</div>
            <div className="grid grid-cols-3 gap-3">
              {JAVA_VERSIONS.map(({ v, label, desc, color }) => (
                <button key={v} type="button" onClick={() => setTargetVersion(v)}
                  className={`py-4 rounded-xl border-2 text-center transition-all
                    ${targetVersion === v ? color : 'border-gray-700 text-gray-500 hover:border-gray-600'}`}>
                  <div className="text-base font-bold">{label}</div>
                  <div className="text-xs mt-0.5 opacity-70">{desc}</div>
                </button>
              ))}
            </div>
          </div>

          {error && (
            <div className="bg-red-500/10 border border-red-500/30 rounded-xl px-4 py-3 text-red-400 text-sm flex items-center gap-2">
              <span>⚠</span> {error}
            </div>
          )}

          {loading && uploadProgress > 0 && uploadProgress < 100 && (
            <div className="bg-gray-900 border border-gray-800 rounded-xl px-4 py-3">
              <div className="flex justify-between text-xs text-gray-400 mb-2">
                <span>Uploading...</span><span>{uploadProgress}%</span>
              </div>
              <div className="w-full bg-gray-800 rounded-full h-1.5">
                <div className="bg-orange-500 h-1.5 rounded-full transition-all" style={{ width: `${uploadProgress}%` }} />
              </div>
            </div>
          )}

          <button onClick={handleSubmit} disabled={loading}
            className="w-full py-4 bg-orange-500 hover:bg-orange-600 disabled:bg-gray-800 disabled:text-gray-600
              text-white font-semibold rounded-xl transition-all flex items-center justify-center gap-2 text-sm shadow-lg shadow-orange-500/20">
            {loading
              ? <><span className="animate-spin inline-block">⟳</span> Starting Migration...</>
              : mode === 'file'
                ? <>📄 Migrate File to Java {targetVersion}</>
                : <>⚡ Migrate to Java {targetVersion}</>
            }
          </button>
        </div>

        {/* Right: Info panel */}
        <div className="lg:col-span-2 space-y-5">
          <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <div className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-4">What Gets Migrated</div>
            <ul className="space-y-2.5">
              {WHAT_GETS_FIXED.map((item, i) => (
                <li key={i} className="flex items-start gap-2.5 text-xs text-gray-400">
                  <span className="shrink-0 mt-0.5">{item.icon}</span>
                  <span>{item.text}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <div className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-4">LLM Call Budget</div>
            <div className="space-y-2">
              {[
                { label: 'Best case', value: '3 calls', color: 'text-green-400' },
                { label: 'Typical', value: '5–7 calls', color: 'text-yellow-400' },
                { label: 'Worst case', value: '10–12 calls', color: 'text-red-400' },
              ].map(b => (
                <div key={b.label} className="flex justify-between items-center">
                  <span className="text-xs text-gray-500">{b.label}</span>
                  <span className={`text-xs font-semibold ${b.color}`}>{b.value}</span>
                </div>
              ))}
            </div>
            <div className="mt-4 pt-4 border-t border-gray-800 text-xs text-gray-600 leading-relaxed">
              Plan generation · Report summary · Error resolution (per retry)
            </div>
          </div>

          <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <div className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-4">Requirements</div>
            <div className="space-y-2">
              {[
                { label: 'Python', value: '3.10+', ok: true },
                { label: 'Node.js', value: '18+', ok: true },
                { label: 'Maven', value: 'For build validation', ok: false },
                { label: 'Java 21 JDK', value: 'For compilation check', ok: false },
              ].map(r => (
                <div key={r.label} className="flex justify-between items-center">
                  <span className="text-xs text-gray-400">{r.label}</span>
                  <span className={`text-xs ${r.ok ? 'text-green-400' : 'text-yellow-500'}`}>{r.value}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
