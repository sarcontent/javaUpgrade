import { useState, useEffect } from 'react'
import axios from 'axios'

const AVAILABLE_MODELS = [
  { id: 'openai/gpt-oss-120b', label: 'GPT-OSS 120B', desc: 'Best quality, slower' },
  { id: 'openai/gpt-oss-20b',  label: 'GPT-OSS 20B',  desc: 'Faster, lighter' },
  { id: 'qwen/qwen3.8-27b',    label: 'Qwen 3.8 27B', desc: 'Alternative model' },
]

const DEFAULT_PREFS = {
  defaultTargetVersion: '21',
  maxBuildRetries: 3,
  autoRedirectToReport: true,
  showLiveLog: true,
  theme: 'dark',
}

function Toggle({ checked, onChange }) {
  return (
    <button onClick={() => onChange(!checked)}
      className={`relative w-10 h-5 rounded-full transition-all ${checked ? 'bg-orange-500' : 'bg-gray-700'}`}>
      <span className={`absolute top-0.5 w-4 h-4 bg-white rounded-full shadow transition-all ${checked ? 'left-5' : 'left-0.5'}`} />
    </button>
  )
}

export default function Settings() {
  const [health, setHealth] = useState(null)
  const [testing, setTesting] = useState(false)
  const [testResult, setTestResult] = useState(null)
  const [prefs, setPrefs] = useState(DEFAULT_PREFS)
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    axios.get('/api/../health').then(r => setHealth(r.data)).catch(() => {})
    try {
      const stored = JSON.parse(localStorage.getItem('migration_prefs') || '{}')
      setPrefs(p => ({ ...p, ...stored }))
    } catch { }
  }, [])

  const setPref = (key, val) => setPrefs(p => ({ ...p, [key]: val }))

  const savePrefs = () => {
    localStorage.setItem('migration_prefs', JSON.stringify(prefs))
    setSaved(true)
    setTimeout(() => setSaved(false), 2000)
  }

  const testConnection = async () => {
    setTesting(true)
    setTestResult(null)
    try {
      const start = Date.now()
      const r = await axios.get('/api/../health')
      const ms = Date.now() - start
      setTestResult({ ok: true, msg: `Connected · ${ms}ms · Model: ${r.data.model}` })
    } catch (e) {
      setTestResult({ ok: false, msg: e.message || 'Connection failed' })
    } finally {
      setTesting(false)
    }
  }

  const clearAllData = () => {
    if (window.confirm('Clear all migration history and preferences?')) {
      localStorage.clear()
      setPrefs(DEFAULT_PREFS)
    }
  }

  return (
    <div className="p-6 max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Settings</h1>
        <p className="text-gray-500 text-sm mt-1">Platform configuration and preferences</p>
      </div>

      {/* Backend status */}
      <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
        <h3 className="text-sm font-semibold text-white mb-4">Backend Connection</h3>
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className={`w-2.5 h-2.5 rounded-full ${health ? 'bg-green-400' : 'bg-red-400'}`} />
            <div>
              <div className="text-sm text-white">{health ? 'Connected' : 'Disconnected'}</div>
              <div className="text-xs text-gray-500 mt-0.5">http://localhost:8000</div>
            </div>
          </div>
          <button onClick={testConnection} disabled={testing}
            className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg text-xs transition-all disabled:opacity-50">
            {testing ? '⟳ Testing...' : 'Test Connection'}
          </button>
        </div>
        {testResult && (
          <div className={`text-xs px-3 py-2 rounded-lg ${testResult.ok ? 'bg-green-500/10 text-green-400' : 'bg-red-500/10 text-red-400'}`}>
            {testResult.ok ? '✓' : '✗'} {testResult.msg}
          </div>
        )}
      </div>

      {/* Active model */}
      <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
        <h3 className="text-sm font-semibold text-white mb-1">Active LLM Model</h3>
        <p className="text-xs text-gray-500 mb-4">
          Model is set in <span className="font-mono text-gray-400">backend/.env</span> — restart backend to change.
        </p>
        <div className="space-y-2">
          {AVAILABLE_MODELS.map(m => {
            const isActive = health?.model === m.id
            return (
              <div key={m.id}
                className={`flex items-center justify-between px-4 py-3 rounded-xl border transition-all
                  ${isActive ? 'border-orange-500/40 bg-orange-500/5' : 'border-gray-800 bg-gray-800/50'}`}>
                <div>
                  <div className={`text-sm font-medium ${isActive ? 'text-orange-400' : 'text-gray-400'}`}>{m.label}</div>
                  <div className="text-xs text-gray-600 mt-0.5">{m.id}</div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs text-gray-600">{m.desc}</span>
                  {isActive && (
                    <span className="text-xs bg-orange-500/20 text-orange-400 px-2 py-0.5 rounded-full font-medium">Active</span>
                  )}
                </div>
              </div>
            )
          })}
        </div>
        <div className="mt-4 bg-gray-800 rounded-lg p-3 text-xs text-gray-500">
          To switch model, edit <span className="font-mono text-gray-400">GROQ_MODEL_ID</span> in{' '}
          <span className="font-mono text-gray-400">backend/.env</span> and restart the backend server.
        </div>
      </div>

      {/* Migration preferences */}
      <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
        <h3 className="text-sm font-semibold text-white mb-5">Migration Preferences</h3>
        <div className="space-y-5">
          {/* Default target version */}
          <div className="flex items-center justify-between">
            <div>
              <div className="text-sm text-white">Default Target Version</div>
              <div className="text-xs text-gray-500 mt-0.5">Pre-selected when starting a new migration</div>
            </div>
            <div className="flex gap-1 bg-gray-800 rounded-lg p-1">
              {['11', '17', '21'].map(v => (
                <button key={v} onClick={() => setPref('defaultTargetVersion', v)}
                  className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all
                    ${prefs.defaultTargetVersion === v ? 'bg-orange-500 text-white' : 'text-gray-400 hover:text-white'}`}>
                  Java {v}
                </button>
              ))}
            </div>
          </div>

          {/* Max retries */}
          <div className="flex items-center justify-between">
            <div>
              <div className="text-sm text-white">Max Build Retries</div>
              <div className="text-xs text-gray-500 mt-0.5">How many times to retry failed builds</div>
            </div>
            <div className="flex gap-1 bg-gray-800 rounded-lg p-1">
              {[1, 2, 3, 5].map(n => (
                <button key={n} onClick={() => setPref('maxBuildRetries', n)}
                  className={`w-9 py-1.5 rounded-md text-xs font-medium transition-all
                    ${prefs.maxBuildRetries === n ? 'bg-orange-500 text-white' : 'text-gray-400 hover:text-white'}`}>
                  {n}
                </button>
              ))}
            </div>
          </div>

          {/* Toggles */}
          {[
            { key: 'autoRedirectToReport', label: 'Auto-redirect to report', desc: 'Automatically navigate to report when migration completes' },
            { key: 'showLiveLog', label: 'Show live log feed', desc: 'Display real-time step log on the status page' },
          ].map(t => (
            <div key={t.key} className="flex items-center justify-between">
              <div>
                <div className="text-sm text-white">{t.label}</div>
                <div className="text-xs text-gray-500 mt-0.5">{t.desc}</div>
              </div>
              <Toggle checked={prefs[t.key]} onChange={v => setPref(t.key, v)} />
            </div>
          ))}
        </div>

        <div className="mt-6 pt-5 border-t border-gray-800 flex items-center gap-3">
          <button onClick={savePrefs}
            className="px-5 py-2 bg-orange-500 hover:bg-orange-600 text-white rounded-lg text-sm font-semibold transition-all">
            {saved ? '✓ Saved!' : 'Save Preferences'}
          </button>
          <button onClick={() => setPrefs(DEFAULT_PREFS)}
            className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-400 rounded-lg text-sm transition-all">
            Reset Defaults
          </button>
        </div>
      </div>

      {/* Stack info */}
      <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
        <h3 className="text-sm font-semibold text-white mb-4">Platform Stack</h3>
        <div className="grid grid-cols-2 gap-3 text-xs">
          {[
            ['Backend', 'FastAPI (Python 3.10+)'],
            ['Frontend', 'React + Vite + Tailwind CSS'],
            ['LLM', 'Groq API'],
            ['Embeddings', 'sentence-transformers'],
            ['Vector Store', 'FAISS (local)'],
            ['Code Transform', 'OpenRewrite + regex rules'],
          ].map(([k, v]) => (
            <div key={k} className="flex justify-between bg-gray-800 rounded-lg px-3 py-2">
              <span className="text-gray-500">{k}</span>
              <span className="text-gray-300 font-medium">{v}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Danger zone */}
      <div className="bg-red-500/5 border border-red-500/20 rounded-2xl p-6">
        <h3 className="text-sm font-semibold text-red-400 mb-1">Danger Zone</h3>
        <p className="text-xs text-gray-500 mb-4">These actions cannot be undone.</p>
        <button onClick={clearAllData}
          className="px-4 py-2 bg-red-500/10 hover:bg-red-500/20 text-red-400 border border-red-500/30 rounded-lg text-sm transition-all">
          Clear All Local Data
        </button>
      </div>
    </div>
  )
}
