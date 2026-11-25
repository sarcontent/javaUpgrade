export default function About() {
  return (
    <div className="p-6 max-w-5xl mx-auto space-y-10 pb-16">

      {/* Hero */}
      <div className="relative bg-gradient-to-br from-gray-900 via-gray-900 to-orange-950/30 rounded-2xl border border-gray-800 p-8 overflow-hidden">
        <div className="absolute top-0 right-0 w-72 h-72 bg-orange-500/5 rounded-full -translate-y-1/2 translate-x-1/2" />
        <div className="relative">
          <div className="flex flex-wrap gap-2 mb-4">
            {['AI-Powered', 'Groq LLM', 'RAG + FAISS', 'OpenRewrite', 'FastAPI', 'React'].map(t => (
              <span key={t} className="px-2.5 py-0.5 bg-orange-500/15 text-orange-400 text-xs rounded-full font-medium border border-orange-500/20">{t}</span>
            ))}
          </div>
          <h1 className="text-3xl font-bold text-white mb-3">Java Modernization Agent</h1>
          <p className="text-gray-400 max-w-2xl leading-relaxed">
            An end-to-end AI platform that automatically migrates Java 8/11 projects to Java 17 or 21 —
            combining LLM planning, retrieval-augmented generation, rule-based code transforms,
            build validation, and human-in-the-loop review into a single 9-step pipeline.
          </p>
        </div>
      </div>

      {/* Tech Stack */}
      <Section title="🛠️ Technology Stack">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {[
            { layer: 'LLM', name: 'Groq API', model: 'llama-3.3-70b-versatile', color: 'border-orange-500/30 bg-orange-500/5', badge: 'text-orange-400 bg-orange-500/15',
              desc: 'Used for migration plan generation, AI summary report writing, and error resolution suggestions. Free tier available — typically 3–12 LLM calls per migration.' },
            { layer: 'Embeddings', name: 'sentence-transformers', model: 'all-MiniLM-L6-v2', color: 'border-purple-500/30 bg-purple-500/5', badge: 'text-purple-400 bg-purple-500/15',
              desc: 'Converts migration documentation into 384-dimensional vectors locally. No API key needed — runs fully offline on CPU.' },
            { layer: 'Vector Store', name: 'FAISS', model: 'Local index', color: 'border-blue-500/30 bg-blue-500/5', badge: 'text-blue-400 bg-blue-500/15',
              desc: 'Facebook AI Similarity Search stores and retrieves the 25+ Java migration knowledge documents. Enables semantic search for relevant migration rules during planning.' },
            { layer: 'Code Transforms', name: 'OpenRewrite + Rules', model: '30+ regex rules', color: 'border-cyan-500/30 bg-cyan-500/5', badge: 'text-cyan-400 bg-cyan-500/15',
              desc: 'OpenRewrite CLI handles structural Java refactoring. Custom regex rules cover Base64, JUnit 4→5, javax→jakarta, deprecated API replacements, and compiler config fixes.' },
            { layer: 'Backend', name: 'FastAPI', model: 'Python 3.12', color: 'border-green-500/30 bg-green-500/5', badge: 'text-green-400 bg-green-500/15',
              desc: 'Async REST API with background task execution. Exposes endpoints for upload, status polling, HITL review decisions, report download, and job history.' },
            { layer: 'Frontend', name: 'React + Vite + Tailwind', model: 'Node 18+', color: 'border-pink-500/30 bg-pink-500/5', badge: 'text-pink-400 bg-pink-500/15',
              desc: 'Single-page app with live progress polling, human review panels, migration report viewer, changelog table, and HTML/PDF report download.' },
          ].map(s => (
            <div key={s.layer} className={`rounded-xl border p-5 ${s.color}`}>
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs text-gray-500 uppercase tracking-wider font-semibold">{s.layer}</span>
                <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${s.badge}`}>{s.model}</span>
              </div>
              <div className="text-sm font-bold text-white mb-2">{s.name}</div>
              <p className="text-xs text-gray-400 leading-relaxed">{s.desc}</p>
            </div>
          ))}
        </div>
      </Section>

      {/* 9-Step Pipeline */}
      <Section title="⚙️ 9-Step Migration Pipeline">
        <div className="space-y-3">
          {[
            { n: 1, label: 'Version Detection Agent', color: 'bg-blue-500', icon: '🔍',
              what: 'Scans pom.xml / build.gradle to detect Java version, build tool (Maven/Gradle), Spring Boot version, and all dependencies.',
              how: 'Regex parsing of build files. Outputs a structured ProjectAnalysis object used by all downstream agents.' },
            { n: 2, label: 'Project Analysis Agent', color: 'bg-indigo-500', icon: '🧪',
              what: 'Walks every .java file to find deprecated API usages, removed modules (javax.xml.bind, sun.* imports), and migration blockers.',
              how: 'AST-free regex scanning across the full source tree. Flags issues by category for the planner.' },
            { n: 3, label: 'RAG Knowledge Retrieval', color: 'bg-purple-500', icon: '📚',
              what: 'Retrieves the most relevant Java migration documentation chunks for the detected issues.',
              how: 'Query is embedded with all-MiniLM-L6-v2, then FAISS cosine similarity search returns top-k chunks from 25+ indexed migration guides.' },
            { n: 4, label: 'Migration Planner Agent', color: 'bg-violet-500', icon: '🧠',
              what: 'Generates a structured, prioritized migration plan listing every change needed with rationale.',
              how: '1 Groq LLM call with the analysis + RAG context as prompt. Returns a JSON plan consumed by the transformation engine.' },
            { n: 5, label: 'Transformation Engine', color: 'bg-orange-500', icon: '⚡',
              what: 'Applies all code changes: dependency upgrades in pom.xml, API replacements, import migrations, compiler config fixes, and test resource creation.',
              how: 'OpenRewrite CLI for structural refactoring + 30+ ordered regex rules. Post-processing handles edge cases like Base64.Encoder.encode() → encodeToString().' },
            { n: 6, label: 'Change Tracker', color: 'bg-yellow-500', icon: '📝',
              what: 'Records every single change with file name, before value, after value, reason, risk level, and timestamp.',
              how: 'In-memory ChangeTracker accumulates ChangeRecord objects throughout the pipeline. Feeds the final report and changelog.' },
            { n: 7, label: 'Build Validation Agent', color: 'bg-cyan-500', icon: '🏗️',
              what: 'Runs mvn clean verify (or gradle build) on the migrated project to confirm it compiles and all tests pass.',
              how: 'subprocess.run with inline JAVA_HOME and PATH set to JDK 21 and Maven. Parses stdout for BUILD SUCCESS / FAILURE.' },
            { n: 8, label: 'Error Resolution Agent', color: 'bg-red-500', icon: '🔧',
              what: 'If the build fails, AI analyzes the compiler errors and applies targeted fixes, then retries the build.',
              how: '1 Groq LLM call per retry with the build error log as context. Applies patch transforms and re-runs validation. Up to N retries (configurable).' },
            { n: 9, label: 'Report Generator', color: 'bg-green-500', icon: '📋',
              what: 'Produces a full migration report: AI narrative summary, KPI stats, risk breakdown, and the complete detailed changelog.',
              how: '1 Groq LLM call for the summary. Report rendered as JSON (API), interactive React page, downloadable HTML, and PDF via xhtml2pdf + Jinja2.' },
          ].map((step, i) => (
            <div key={step.n} className="flex gap-4 bg-gray-900 border border-gray-800 rounded-xl p-5 hover:border-gray-700 transition-all">
              <div className="flex flex-col items-center gap-1 shrink-0">
                <div className={`w-9 h-9 ${step.color} rounded-lg flex items-center justify-center text-white text-sm font-bold shadow-lg`}>{step.n}</div>
                {i < 8 && <div className="w-px flex-1 bg-gray-800 mt-1" style={{minHeight: '20px'}} />}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-base">{step.icon}</span>
                  <span className="text-sm font-bold text-white">{step.label}</span>
                </div>
                <p className="text-xs text-gray-300 mb-2 leading-relaxed"><span className="text-gray-500 font-semibold">WHAT: </span>{step.what}</p>
                <p className="text-xs text-gray-400 leading-relaxed"><span className="text-gray-500 font-semibold">HOW: </span>{step.how}</p>
              </div>
            </div>
          ))}
        </div>
      </Section>

      {/* HITL */}
      <Section title="👤 Human-in-the-Loop (HITL) Review">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {[
            { cp: 'Checkpoint 1', title: 'Post-Transformation Review', icon: '🔄', color: 'border-yellow-500/30 bg-yellow-500/5 text-yellow-400',
              desc: 'After all code transforms are applied, the pipeline pauses and shows a full table of every change — file, type, risk level, and reason. Human approves to proceed to build or rejects to stop.' },
            { cp: 'Checkpoint 2', title: 'Build Success Review', icon: '✅', color: 'border-green-500/30 bg-green-500/5 text-green-400',
              desc: 'After a successful build, the full Maven/Gradle output is shown. Human confirms the build looks clean before the final report is generated.' },
            { cp: 'Checkpoint 3', title: 'Build Failure Review', icon: '⚠️', color: 'border-red-500/30 bg-red-500/5 text-red-400',
              desc: 'If the build fails, the error log is shown and the human decides whether to let the AI attempt an automated fix and retry, or stop the migration.' },
          ].map(c => (
            <div key={c.cp} className={`rounded-xl border p-5 ${c.color.split(' ').slice(0,2).join(' ')}`}>
              <div className="text-2xl mb-2">{c.icon}</div>
              <div className={`text-xs font-semibold mb-1 ${c.color.split(' ')[2]}`}>{c.cp}</div>
              <div className="text-sm font-bold text-white mb-2">{c.title}</div>
              <p className="text-xs text-gray-400 leading-relaxed">{c.desc}</p>
            </div>
          ))}
        </div>
      </Section>

      {/* Architecture */}
      <Section title="🏗️ System Architecture">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 space-y-5">
          {[
            { layer: 'Frontend (React + Vite)', items: ['Home — upload ZIP or enter Git URL, select target Java version', 'MigrationStatus — live progress polling every 2s, HITL review panels', 'Report — KPI cards, risk charts, AI summary, changelog, HTML/PDF download', 'Dashboard, History, Performance, Knowledge Base, Settings pages'] },
            { layer: 'Backend (FastAPI)', items: ['POST /api/migrate/upload — accepts ZIP, starts background migration task', 'GET /api/migrate/{id}/status — returns live job state for polling', 'POST /api/migrate/{id}/review — submits approve/reject HITL decision', 'GET /api/migrate/{id}/report/download?format=html|pdf — renders Jinja2 template'] },
            { layer: 'Agent Layer (Python)', items: ['VersionDetectionAgent — parses build files', 'ProjectAnalysisAgent — scans Java source for deprecated APIs', 'MigrationPlannerAgent — calls Groq LLM with RAG context', 'BuildValidationAgent — runs Maven/Gradle subprocess', 'ErrorResolutionAgent — calls Groq LLM with error log'] },
            { layer: 'Services Layer (Python)', items: ['TransformationEngine — OpenRewrite CLI + 30+ regex rules', 'ChangeTracker — accumulates all change records', 'ReportGenerator — calls Groq LLM for summary, builds MigrationReport', 'MigrationOrchestrator — coordinates all 9 steps + HITL async events'] },
            { layer: 'RAG Layer (Python)', items: ['MigrationKnowledgeBase — 25+ Java migration documents indexed at startup', 'FAISS index — cosine similarity search over sentence-transformer embeddings', 'Documents cover: Java 8→11, 11→17, 17→21, Spring Boot 2→3, javax→jakarta, JUnit 4→5'] },
          ].map(l => (
            <div key={l.layer}>
              <div className="text-xs font-bold text-orange-400 uppercase tracking-wider mb-2">{l.layer}</div>
              <ul className="space-y-1">
                {l.items.map((item, i) => (
                  <li key={i} className="flex items-start gap-2 text-xs text-gray-400">
                    <span className="text-gray-600 mt-0.5 shrink-0">▸</span>{item}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </Section>

      {/* LLM Budget */}
      <Section title="💬 LLM Call Budget">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {[
            { label: 'Best Case', calls: '3 calls', detail: 'Plan + Report + no errors', color: 'text-green-400 bg-green-500/10 border-green-500/20' },
            { label: 'Typical', calls: '5–7 calls', detail: 'Plan + 1–2 error fixes + Report', color: 'text-yellow-400 bg-yellow-500/10 border-yellow-500/20' },
            { label: 'Worst Case', calls: '10–12 calls', detail: 'Plan + max retries + Report', color: 'text-red-400 bg-red-500/10 border-red-500/20' },
          ].map(b => (
            <div key={b.label} className={`rounded-xl border p-5 text-center ${b.color.split(' ').slice(1).join(' ')}`}>
              <div className={`text-3xl font-bold mb-1 ${b.color.split(' ')[0]}`}>{b.calls}</div>
              <div className="text-sm font-semibold text-white mb-1">{b.label}</div>
              <div className="text-xs text-gray-500">{b.detail}</div>
            </div>
          ))}
        </div>
        <div className="mt-4 bg-gray-900 border border-gray-800 rounded-xl p-4">
          <p className="text-xs text-gray-400 leading-relaxed">
            Each LLM call uses <span className="text-orange-400 font-medium">Groq API (llama-3.3-70b-versatile)</span> — free tier supports ~14,400 requests/day.
            Embeddings run <span className="text-purple-400 font-medium">fully offline</span> via sentence-transformers.
            FAISS vector search is <span className="text-blue-400 font-medium">local and instant</span> — no external calls.
          </p>
        </div>
      </Section>

      {/* What gets migrated */}
      <Section title="🔄 What Gets Automatically Migrated">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {[
            { cat: 'Build Configuration', items: ['Java source/target → release tag', 'Spring Boot 2.x → 3.x parent POM', 'Dependency version upgrades', 'Maven compiler plugin modernization'] },
            { cat: 'API Replacements', items: ['Base64.Encoder.encode() → encodeToString()', 'new Date() → LocalDate/LocalDateTime', 'StringBuffer → StringBuilder', 'javax.xml.bind → jakarta.xml.bind'] },
            { cat: 'Import Migrations', items: ['javax.persistence.* → jakarta.persistence.*', 'javax.servlet.* → jakarta.servlet.*', 'javax.validation.* → jakarta.validation.*', 'sun.* internal API removals flagged'] },
            { cat: 'Framework Updates', items: ['JUnit 4 → JUnit 5 annotations', '@RunWith → @ExtendWith', 'Spring Security config modernization', 'Spring Boot auto-config updates'] },
            { cat: 'Test Infrastructure', items: ['Creates src/test/resources/application.properties', 'H2 in-memory datasource for tests', 'Ensures Spring context loads in CI', 'Test compile errors auto-fixed'] },
            { cat: 'Code Modernization', items: ['Raw types → generics hints', 'Deprecated method replacements', 'OpenRewrite structural refactoring', 'Annotation processing warnings suppressed'] },
          ].map(c => (
            <div key={c.cat} className="bg-gray-900 border border-gray-800 rounded-xl p-4">
              <div className="text-xs font-bold text-white mb-3 pb-2 border-b border-gray-800">{c.cat}</div>
              <ul className="space-y-1.5">
                {c.items.map((item, i) => (
                  <li key={i} className="flex items-start gap-2 text-xs text-gray-400">
                    <span className="text-green-500 shrink-0 mt-0.5">✓</span>{item}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </Section>

      {/* Requirements */}
      <Section title="📋 System Requirements">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { icon: '☕', label: 'Java', value: 'JDK 21', sub: 'For build validation' },
            { icon: '🐍', label: 'Python', value: '3.10+', sub: 'Backend runtime' },
            { icon: '⬡', label: 'Node.js', value: '18+', sub: 'Frontend dev server' },
            { icon: '📦', label: 'Maven', value: '3.9+', sub: 'For Java projects' },
          ].map(r => (
            <div key={r.label} className="bg-gray-900 border border-gray-800 rounded-xl p-4 text-center">
              <div className="text-2xl mb-2">{r.icon}</div>
              <div className="text-xs text-gray-500 mb-1">{r.label}</div>
              <div className="text-sm font-bold text-white">{r.value}</div>
              <div className="text-xs text-gray-600 mt-0.5">{r.sub}</div>
            </div>
          ))}
        </div>
      </Section>

    </div>
  )
}

function Section({ title, children }) {
  return (
    <div>
      <h2 className="text-base font-bold text-white mb-4 flex items-center gap-2">
        {title}
      </h2>
      {children}
    </div>
  )
}
