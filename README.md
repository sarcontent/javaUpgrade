# Java Migration Agent

AI-powered Java project modernization platform using Groq LLM + open-source tools.

## Stack
- **LLM**: Groq API (llama-3.3-70b-versatile) — free tier available
- **Embeddings**: sentence-transformers (all-MiniLM-L6-v2) — runs locally
- **Vector Store**: FAISS — runs locally
- **Code Transform**: OpenRewrite CLI + rule-based transforms
- **Backend**: FastAPI (Python)
- **Frontend**: React + Vite + Tailwind CSS

---

## Setup

### 1. Get Groq API Key
Sign up free at https://console.groq.com → API Keys → Create Key

### 2. Backend
```bash
cd backend
pip install -r requirements.txt

# Edit .env and set your Groq API key
GROQ_API_KEY=gsk_your_key_here

python main.py
# API runs at http://localhost:8000
```

### 3. Frontend
```bash
cd frontend
npm install
npm run dev
# UI runs at http://localhost:3000
```

---

## Usage

1. Open http://localhost:3000
2. Upload a Java project ZIP (or enter Git URL)
3. Select target Java version (11 / 17 / 21)
4. Click **Start Migration**
5. Watch live progress across all 9 steps
6. View full report + download migrated project

---

## Architecture (9 Steps)

| Step | Agent/Service | Description |
|------|--------------|-------------|
| 1 | VersionDetectionAgent | Detects Java version, build tool, frameworks, dependencies |
| 2 | ProjectAnalysisAgent | Scans for deprecated APIs, removed modules |
| 3 | MigrationKnowledgeBase (RAG) | Retrieves migration knowledge via FAISS |
| 4 | MigrationPlannerAgent | LLM generates structured migration plan |
| 5 | TransformationEngine | OpenRewrite + rule-based code transforms |
| 6 | ChangeTracker | Records every change with before/after/reason/risk |
| 7 | BuildValidationAgent | Runs mvn/gradle build + tests |
| 8 | ErrorResolutionAgent | AI analyzes failures, applies fixes, retries |
| 9 | ReportGenerator | LLM writes summary + full changelog |

---

## LLM Call Budget
- Plan generation: 1 call
- Report summary: 1 call  
- Error resolution (per retry): 1 call
- **Best case: 3 calls | Typical: 5-7 calls | Worst: 10-12 calls**

---

## Requirements
- Python 3.10+
- Node.js 18+
- Maven (for Java projects using Maven)
- Gradle (for Gradle projects)
- Java 21 JDK installed (for build validation)
