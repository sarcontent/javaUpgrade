import os
import asyncio
import logging
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
import aiofiles

from models.schemas import MigrationJobStatus, MigrationRequest
from services.migration_orchestrator import MigrationOrchestrator
from utils.config import get_settings
from rag.migration_docs import MIGRATION_DOCUMENTS
from data.curated_examples import get_curated_examples, get_service_example

import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

settings = get_settings()
app = FastAPI(
    title="Java Migration Agent API",
    description="AI-powered Java project modernization platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = MigrationOrchestrator()

# Ensure directories exist
Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
Path(settings.workspace_dir).mkdir(parents=True, exist_ok=True)
Path(settings.rag_index_dir).mkdir(parents=True, exist_ok=True)


@app.get("/health")
def health():
    s = get_settings()
    return {"status": "ok", "service": "Java Migration Agent", "model": s.groq_model_id}


@app.post("/api/migrate/file", response_model=dict)
async def migrate_single_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    target_java_version: str = Form(default="21"),
):
    """Upload a single .java or .txt file and migrate it."""
    filename = file.filename or ""
    if not (filename.endswith(".java") or filename.endswith(".txt")):
        raise HTTPException(status_code=400, detail="Only .java or .txt files are supported")

    job_id = orchestrator.create_job(input_type="file")
    upload_path = os.path.join(settings.upload_dir, f"{job_id}_{filename}")

    async with aiofiles.open(upload_path, "wb") as f:
        content = await file.read()
        await f.write(content)

    background_tasks.add_task(
        _run_migration_task, job_id, None, None, target_java_version, upload_path
    )
    return {"job_id": job_id, "message": "File migration started", "target_version": target_java_version, "filename": filename}


@app.post("/api/migrate/upload", response_model=dict)
async def migrate_upload(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    target_java_version: str = Form(default="21"),
):
    """Upload a ZIP file and start migration."""
    if not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only ZIP files are supported")

    job_id = orchestrator.create_job(input_type="zip")
    upload_path = os.path.join(settings.upload_dir, f"{job_id}.zip")

    async with aiofiles.open(upload_path, "wb") as f:
        content = await file.read()
        await f.write(content)

    background_tasks.add_task(
        _run_migration_task, job_id, upload_path, None, target_java_version
    )

    return {"job_id": job_id, "message": "Migration started", "target_version": target_java_version}


@app.post("/api/migrate/git", response_model=dict)
async def migrate_git(
    background_tasks: BackgroundTasks,
    request: MigrationRequest,
):
    """Clone a Git repository and start migration."""
    if not request.git_url:
        raise HTTPException(status_code=400, detail="git_url is required")

    job_id = orchestrator.create_job(input_type="git")
    background_tasks.add_task(
        _run_migration_task, job_id, None, request.git_url, request.target_java_version
    )

    return {"job_id": job_id, "message": "Migration started", "target_version": request.target_java_version}


class ReviewDecision(BaseModel):
    decision: str  # "approve" | "reject"


@app.post("/api/migrate/{job_id}/review")
def submit_review(job_id: str, body: ReviewDecision):
    """Human approves or rejects a HITL checkpoint."""
    job = orchestrator.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status.value != "awaiting_review":
        raise HTTPException(status_code=400, detail="Job is not awaiting review")
    orchestrator.submit_review(job_id, body.decision)
    return {"job_id": job_id, "decision": body.decision}


@app.get("/api/migrate/{job_id}/status")
def get_status(job_id: str):
    """Get current migration job status and progress."""
    job = orchestrator.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.get("/api/migrate/{job_id}/report")
def get_report(job_id: str):
    """Get the full migration report for a completed job."""
    job = orchestrator.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if not job.report:
        raise HTTPException(status_code=404, detail="Report not yet available")
    return job.report


@app.get("/api/migrate/{job_id}/changelog")
def get_changelog(job_id: str):
    """Get the detailed change log for a completed job."""
    job = orchestrator.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if not job.report:
        raise HTTPException(status_code=404, detail="Report not yet available")
    return {"job_id": job_id, "changes": job.report.change_log}


@app.get("/api/migrate/{job_id}/download")
def download_project(job_id: str):
    """Download the migrated project as a ZIP file."""
    import zipfile
    import tempfile

    job = orchestrator.get_job(job_id)
    if not job or not job.report:
        raise HTTPException(status_code=404, detail="Job not found or not completed")

    project_path = os.path.join(settings.workspace_dir, job_id, "project")
    if not os.path.exists(project_path):
        raise HTTPException(status_code=404, detail="Migrated project not found")

    zip_path = os.path.join(settings.workspace_dir, job_id, "migrated_project.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if d not in {"target", "build", ".git"}]
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, project_path)
                zf.write(file_path, arcname)

    return FileResponse(
        zip_path,
        media_type="application/zip",
        filename=f"migrated_project_{job_id[:8]}.zip",
    )


@app.get("/api/jobs")
def list_jobs():
    """List all migration jobs."""
    return {"jobs": orchestrator.get_all_jobs()}


@app.get("/api/knowledge")
def list_knowledge():
    """Return all indexed RAG documents with source metadata."""
    from rag.knowledge_base import get_knowledge_base
    kb = get_knowledge_base()
    return {
        "documents": kb.documents,
        "total": len(kb.documents),
        "summary": kb.get_summary(),
    }


@app.post("/api/knowledge/rebuild")
def rebuild_knowledge():
    """Re-fetch official docs and rebuild the FAISS index."""
    from rag.knowledge_base import get_knowledge_base
    kb = get_knowledge_base()
    summary = kb.rebuild_index()
    return {"status": "rebuilt", "summary": summary}


@app.get("/api/stats")
def get_stats():
    """Aggregate stats across all jobs for the performance dashboard."""
    jobs = orchestrator.get_all_jobs()
    completed = [j for j in jobs if j.status.value == "completed" and j.report]
    failed = [j for j in jobs if j.status.value == "failed"]
    total = len(jobs)

    total_changes = sum(len(j.report.change_log) for j in completed)
    total_files_modified = sum(j.report.files_modified for j in completed)
    build_successes = sum(1 for j in completed if j.report.build_status == "SUCCESS")

    version_dist: dict = {}
    risk_dist: dict = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    change_type_dist: dict = {}

    for j in completed:
        tv = j.report.target_version
        version_dist[tv] = version_dist.get(tv, 0) + 1
        for c in j.report.change_log:
            risk_key = c.risk_level.value if hasattr(c.risk_level, 'value') else str(c.risk_level)
            risk_dist[risk_key] = risk_dist.get(risk_key, 0) + 1
            change_type_dist[c.change_type] = change_type_dist.get(c.change_type, 0) + 1

    return {
        "total_jobs": total,
        "completed": len(completed),
        "failed": len(failed),
        "running": total - len(completed) - len(failed),
        "success_rate": round(len(completed) / total * 100, 1) if total else 0,
        "build_success_rate": round(build_successes / len(completed) * 100, 1) if completed else 0,
        "total_changes_applied": total_changes,
        "total_files_modified": total_files_modified,
        "avg_changes_per_job": round(total_changes / len(completed), 1) if completed else 0,
        "target_version_distribution": version_dist,
        "risk_distribution": risk_dist,
        "change_type_distribution": change_type_dist,
        "model": get_settings().groq_model_id,
        "embedding_model": get_settings().embedding_model_id,
    }


@app.get("/api/demo/examples")
def get_demo_examples():
    """Return all curated Java 8 → Java 21 demo examples. Separate from actual migration results."""
    return {"source": "curated_demo", "examples": get_curated_examples()}


@app.get("/api/demo/examples/{service_name}")
def get_demo_service(service_name: str):
    """Return a single curated service example by file name (e.g. UserService.java)."""
    example = get_service_example(service_name)
    if not example:
        raise HTTPException(status_code=404, detail=f"No curated example for '{service_name}'")
    return {"source": "curated_demo", "example": example}


@app.get("/api/debug/last-error")
def last_error():
    """Return the error from the most recent failed job."""
    jobs = orchestrator.get_all_jobs()
    failed = [j for j in jobs if j.error]
    if not failed:
        return {"error": None, "model": get_settings().groq_model_id}
    last = failed[-1]
    return {"job_id": last.job_id, "error": last.error, "model": get_settings().groq_model_id}


@app.get("/api/migrate/{job_id}/report/download")
def download_report(job_id: str, format: str = "html"):
    """Download the migration report as HTML or PDF."""
    import io
    from datetime import datetime
    from jinja2 import Environment, FileSystemLoader
    from fastapi.responses import HTMLResponse, StreamingResponse

    job = orchestrator.get_job(job_id)
    if not job or not job.report:
        raise HTTPException(status_code=404, detail="Report not available")

    template_dir = os.path.join(os.path.dirname(__file__), "services")
    env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
    template = env.get_template("report_template.html")
    html = template.render(
        report=job.report,
        generated_at=datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
    )

    if format == "pdf":
        try:
            from xhtml2pdf import pisa
            buf = io.BytesIO()
            pisa.CreatePDF(io.StringIO(html), dest=buf)
            buf.seek(0)
            return StreamingResponse(
                buf,
                media_type="application/pdf",
                headers={"Content-Disposition": f'attachment; filename="migration_report_{job_id[:8]}.pdf"'},
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"PDF generation failed: {e}")

    return HTMLResponse(
        content=html,
        headers={"Content-Disposition": f'attachment; filename="migration_report_{job_id[:8]}.html"'},
    )


@app.get("/api/migrate/{job_id}/download-file")
def download_single_file(job_id: str):
    """Download the single migrated file directly."""
    job = orchestrator.get_job(job_id)
    if not job or not job.report:
        raise HTTPException(status_code=404, detail="Job not found or not completed")

    project_path = os.path.join(settings.workspace_dir, job_id, "project")
    # Find the .java file in the flat project dir
    for fname in os.listdir(project_path):
        if fname.endswith(".java") or fname.endswith(".txt"):
            return FileResponse(
                os.path.join(project_path, fname),
                media_type="text/plain",
                filename=fname,
            )
    raise HTTPException(status_code=404, detail="Migrated file not found")


async def _run_migration_task(
    job_id: str,
    zip_path: Optional[str],
    git_url: Optional[str],
    target_version: str,
    single_file_path: Optional[str] = None,
):
    await orchestrator.run_migration(job_id, zip_path, git_url, target_version, single_file_path)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
