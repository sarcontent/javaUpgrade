# AI-Powered Struts to Spring Boot Migration Tool

A FastAPI prototype that accepts a Git URL, inventories an existing Struts application, creates an AI-assisted Spring Boot 3 / Java 17 project, optionally runs Maven packaging with up to three bounded build/repair attempts, and exposes a downloadable ZIP.

> **Important:** Generated code is a migration draft, not a production guarantee. Always review business logic, authorization, authentication, session behavior, database transactions, validation, JSP rendering, file uploads, and dependency versions. The tool sends selected source excerpts to the configured LLM provider. Do not submit source code unless you are authorized to share it.

## Prerequisites

- Python 3.11+ (Python 3.13 should work with the pinned dependencies)
- Git installed and available on `PATH`
- OpenAI API key with access to the configured model
- Optional: Maven 3.9+ on `PATH` for local build validation

## Windows PowerShell setup

Extract this ZIP, open PowerShell in the `struts_migration_tool` directory, and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Set your key in `.env` (do not commit this file):

```dotenv
OPENAI_API_KEY=your_actual_api_key
OPENAI_MODEL=gpt-4.1-mini
OPENAI_BASE_URL=
WORKSPACE_DIR=./workspace
MAX_REPO_SIZE_MB=100
```

Start the web application:

```powershell
python -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/`. Choose either **Git repository** or **Upload package**, select AWS or GCP deployment configuration, and start the migration. ZIP package upload accepts up to 100 MB compressed / 300 MB expanded. Use **Agent Architecture** to understand the agent responsibilities and **Migration History** to revisit saved local jobs. Download the generated Spring Boot project when conversion completes. The generated project includes Swagger/OpenAPI, a separate application entry point and health endpoints, a provider-specific deployment configuration, and a GitHub Actions workflow. Cloud deployment still requires provider setup described in the generated `DEPLOYMENT.md`. API documentation is at `http://127.0.0.1:8000/docs`.

## API endpoints

- `GET /health` — health check
- `GET /architecture` — agent architecture and orchestration explanation
- `GET /jobs` — migration history page
- `GET /api/jobs` — recent local jobs
- `POST /api/analyze-upload` — multipart form field `package` containing a source ZIP (100 MB compressed / 300 MB expanded limit)
- `POST /api/analyze` — JSON body: `{"repository_url":"https://github.com/owner/repo.git"}`
- `POST /api/convert/{job_id}` — JSON body `{"cloud_provider":"aws"}` or `{"cloud_provider":"gcp"}`; generate provider-specific deployment files, run Maven validation/repair, and create ZIP
- `GET /api/jobs/{job_id}/download` — download the ZIP
- `GET /api/jobs/{job_id}/report` — conversion summary
- `GET /api/jobs/{job_id}` — analysis result

## Workflow notes

- Repository cloning currently expects a Git URL accessible to the account running the app. Do not embed passwords or tokens in the URL.
- Analysis and conversion run synchronously in the HTTP request. Large repositories may exceed web-server/proxy timeouts; for a production deployment, move work into a queue (Celery/RQ/Arq) and expose job status polling.
- The prototype bounds AI source selection to 35 files and AI repair to two attempts. Not all source files can be migrated automatically in one pass.
- If Maven is not installed, the ZIP is still created and build validation is marked `skipped`.
- Workspace data is retained under `workspace/<job_id>/`. Add retention cleanup, authentication, rate limiting, repository host restrictions, and secret scanning before exposing the app publicly.

## Troubleshooting

- `git clone failed` / `WinError 2`: install Git for Windows, reopen PowerShell, and confirm `git --version` works.
- LLM planning/generation unavailable: check `.env`, API billing/limits, model access, and network connectivity.
- Build status `skipped`: install Maven and ensure `mvn -version` works in the same terminal.
- Build status `failed`: inspect the conversion result's `build.log_tail`, generated `MIGRATION_REPORT.md`, and manually fix unsupported legacy features.


## Generated project enhancements

Every generated Spring Boot project includes:
- Springdoc Swagger UI at `/swagger-ui/index.html` and OpenAPI JSON at `/v3/api-docs`.
- `com.migrated.Application` as the application entry point with component scanning rooted at `com.migrated`.
- Separate `/api/health` and `/actuator/health` endpoints.
- A provider-specific deployment setup selected in the UI: AWS Elastic Beanstalk or Google Cloud Run.
- `.github/workflows/deploy.yml`, configured for the selected provider and using OIDC/workload identity rather than committed cloud keys.
- Package normalization and conventional Spring stereotypes for recognizable generated layers (`@Repository` for DAO/repository classes and `@Service` for service classes).

The migration generator can only convert business APIs when the LLM returns usable source conversions. Swagger and deployment configuration are generated deterministically even when AI conversion fails. A successful Maven build does not prove business logic has been migrated or that a cloud deployment succeeded.


## Input modes and UI pages

- **Git repository:** enter a Git HTTPS/SSH URL. The service clones the repository and runs the analyzer.
- **Upload package:** upload a ZIP of the source project. Extraction rejects path traversal and symbolic links, skips `.git`, virtual environments, `node_modules`, Maven `target` and Python cache folders, and enforces compressed/uncompressed size limits.
- **Workspace:** start analysis and conversion and download the resulting project.
- **Agent Architecture:** explains intake, analysis, planning, parallel migration, dependency/security, integration/build, packaging and human-review responsibilities.
- **Migration History:** lists recent local jobs and links to analysis and conversion reports.

The current implementation provides the architecture explanation and migration history UI. A detailed interactive CVE dashboard and side-by-side source-to-target file review are recommended follow-on modules; do not treat them as implemented vulnerability scanning features until the scanner is integrated.

\n## Automatic Maven dependency reconciliation

Before Maven validation, the generator scans Java imports and compares recognized
external packages with `pom.xml`. It adds missing dependencies from a curated
package-to-coordinate catalogue, including `com.google.gson` →
`com.google.code.gson:gson`. Maven missing-package diagnostics are also checked.
Validation retries are bounded.

Unknown packages are reported rather than guessed. Adding a dependency does not
prove its version is vulnerability-free; run a CVE scan and verify the final
packaged dependency tree. Conversion is marked successful only when
`mvn clean verify` passes.


## JSP-to-Thymeleaf migration (default)

The generated application targets Spring Boot 3 / Java 17, Thymeleaf views and an executable JAR. JSP, JSPX and tag source files selected for migration are converted into HTML templates under `src/main/resources/templates/`; the generated Maven scaffold includes `spring-boot-starter-thymeleaf` and configures the standard template location. JSP runtime dependencies are intentionally not added to this JAR profile.

The migration prompt handles common Struts tags when their semantics are evident (forms, text fields, bean output and simple logic tags). Scriptlets, custom tag libraries, Tiles, displaytag, dynamic includes and complex tag behaviour must be marked with TODO comments for manual migration rather than guessed. Review generated templates and the migration report.

Controller generation must preserve evidenced action paths and distinguish GET page rendering from POST form processing. Verify each template form action against the generated controller and test both methods. `mvn clean verify` is the build gate; it does not prove visual or business-flow equivalence.


## Complete dependency reconciliation (updated)

The migration pipeline scans generated Java imports, reads source Maven POMs,
inventories JAR files (including `WEB-INF/lib` and nested `lib` folders), maps
recognised packages/JARs to curated Maven coordinates, and retains unknown JARs
in a project-local Maven repository using clearly labelled `legacy.local` placeholder
coordinates. Maven compiler diagnostics trigger a second dependency pass. The
generated project includes `DEPENDENCY_REVIEW.md`.

Unknown JAR placeholders are not verified vendor coordinates and do not include
transitive dependencies. Review the report, licences, Java 17 compatibility and
security status. Legacy Struts and Java EE servlet/JSP APIs are not copied blindly
into Spring Boot 3. A successful Maven build is not proof of functional equivalence.
