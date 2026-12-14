from pathlib import Path
import json
import logging
import shutil
import uuid
import zipfile

from fastapi import FastAPI, Request, HTTPException, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.config import PROJECT_ROOT, WORKSPACE_DIR
from app.models import MigrationRequest, ConversionRequest
from app.git_service import clone_repository
from app.struts_analyzer import analyze_repository
from app.llm_agent import create_migration_plan, collect_excerpts
from app.migration_service import generate_project
from app.build_service import validate_and_repair

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Struts-to-Spring Boot Migration Assistant", version="0.1.0")
templates = Jinja2Templates(directory=str(PROJECT_ROOT / "app" / "templates"))

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={})

@app.get("/architecture", response_class=HTMLResponse)
def architecture_page(request: Request):
    return templates.TemplateResponse(request=request, name="architecture.html", context={})


@app.get("/jobs", response_class=HTMLResponse)
def jobs_page(request: Request):
    return templates.TemplateResponse(request=request, name="jobs.html", context={})


@app.get("/health")
def health():
    return {"status": "ok", "message": "Migration assistant is running"}


@app.post("/api/analyze-upload")
async def analyze_upload(package: UploadFile = File(...)):
    """Safely extract a ZIP source package and run the existing analysis pipeline."""
    if not (package.filename or "").lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Upload a ZIP package containing the source project.")
    job_id = uuid.uuid4().hex[:12]
    job_dir = (WORKSPACE_DIR / job_id).resolve()
    source_path = job_dir / "source"
    source_path.mkdir(parents=True, exist_ok=False)
    try:
        payload = await package.read(100 * 1024 * 1024 + 1)
        if len(payload) > 100 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="ZIP upload exceeds the 100 MB limit.")
        archive_path = job_dir / "upload.zip"
        archive_path.write_bytes(payload)
        expanded = 0
        with zipfile.ZipFile(archive_path) as archive:
            for info in archive.infolist():
                member = info.filename.replace("\\\\", "/")
                parts = Path(member).parts
                if not member or member.startswith("/") or any(x in {"..", ""} for x in parts):
                    raise HTTPException(status_code=400, detail="ZIP contains an unsafe file path.")
                if any(x in {".git", ".venv", "venv", "node_modules", "target", "__pycache__"} for x in parts):
                    continue
                mode = info.external_attr >> 16
                if (mode & 0o170000) == 0o120000:
                    raise HTTPException(status_code=400, detail="ZIP packages containing symbolic links are not accepted.")
                expanded += info.file_size
                if expanded > 300 * 1024 * 1024:
                    raise HTTPException(status_code=413, detail="Uncompressed package exceeds the 300 MB limit.")
                dest = (source_path / member).resolve()
                if source_path.resolve() not in dest.parents and dest != source_path.resolve():
                    raise HTTPException(status_code=400, detail="ZIP contains an unsafe destination path.")
                if info.is_dir():
                    dest.mkdir(parents=True, exist_ok=True)
                else:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(info) as src, dest.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
        archive_path.unlink(missing_ok=True)
        children = list(source_path.iterdir())
        if len(children) == 1 and children[0].is_dir():
            nested = children[0]
            for child in list(nested.iterdir()):
                shutil.move(str(child), str(source_path / child.name))
            nested.rmdir()
        inventory = analyze_repository(source_path)
        excerpts = collect_excerpts(source_path, inventory)
        warnings, migration_plan, llm_used = [], None, False
        result = {
            "job_id": job_id, "input_type": "package_upload",
            "source_filename": package.filename, "local_path": str(source_path),
            "project_type": "Struts candidate" if inventory["struts_configuration_files"] or inventory["action_class_candidates"] else "Java project; Struts not confidently detected",
            "inventory": inventory, "migration_plan": migration_plan,
            "llm_used": llm_used, "warnings": warnings, "status": "analysis_completed"
        }
        (job_dir / "analysis.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        return JSONResponse(result)
    except HTTPException:
        raise
    except zipfile.BadZipFile:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid ZIP archive.")
    except Exception as exc:
        logger.exception("Package analysis failed")
        raise HTTPException(status_code=500, detail=f"Package analysis failed: {str(exc)[:500]}")
    finally:
        await package.close()


@app.post("/api/analyze")
def analyze(request: MigrationRequest):
    try:
        job_id, source_path = clone_repository(str(request.repository_url))
        inventory = analyze_repository(source_path)
        excerpts = collect_excerpts(source_path, inventory)
        warnings = []
        migration_plan = None
        llm_used = False
        result = {
            "job_id": job_id,
            "repository_url": str(request.repository_url),
            "local_path": str(source_path),
            "project_type": "Struts candidate" if inventory["struts_configuration_files"] or inventory["action_class_candidates"] else "Java project; Struts not confidently detected",
            "inventory": inventory,
            "migration_plan": migration_plan,
            "llm_used": llm_used,
            "warnings": warnings,
            "status": "analysis_completed"
        }
        job_dir = WORKSPACE_DIR / job_id
        (job_dir / "analysis.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        return JSONResponse(result)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.exception("Repository analysis failed")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(exc)[:500]}")


@app.post("/api/convert/{job_id}")
def convert(job_id: str, request: ConversionRequest = ConversionRequest()):
    if not job_id.isalnum() or len(job_id) > 32:
        raise HTTPException(status_code=400, detail="Invalid job id")
    job_dir = (WORKSPACE_DIR / job_id).resolve()
    if WORKSPACE_DIR.resolve() not in job_dir.parents:
        raise HTTPException(status_code=400, detail="Invalid job directory")
    analysis_path = job_dir / "analysis.json"
    if not analysis_path.is_file():
        raise HTTPException(status_code=404, detail="Analysis job not found. Run /api/analyze first.")
    try:
        analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
        if not analysis.get("inventory"):
            raise HTTPException(status_code=400, detail="Analysis inventory is missing; analyze again.")
        conversion = generate_project(job_dir, analysis, cloud_provider=request.cloud_provider)
        zip_path = job_dir / "springboot-project.zip"
        if not zip_path.exists():
            shutil.make_archive(str(zip_path.with_suffix("")), "zip", root_dir=conversion["output_path"])
        build = conversion.get("build") or validate_and_repair(Path(conversion["output_path"]), source_root=Path(analysis["local_path"]))
        result = {
            "job_id": job_id,
            "status": "conversion_completed" if build.get("build_status") in ("passed", "skipped") else "conversion_generated_build_not_passed",
            "output_project": "Spring Boot 3 / Java 17 / Maven",
            "cloud_provider": conversion.get("cloud_provider", request.cloud_provider),
            "generated_file_count": len(conversion["generated_files"]),
            "source_files_considered": conversion["source_files_considered"],
            "file_mappings": conversion["file_mappings"],
            "warnings": conversion["warnings"],
            "build": build,
            "dependency_reconciliation": build.get("dependency_reconciliation", {}),
            "download_url": f"/api/jobs/{job_id}/download",
            "report_url": f"/api/jobs/{job_id}/report",
        }
        (job_dir / "conversion.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        return JSONResponse(result)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Repository conversion failed")
        raise HTTPException(status_code=500, detail=f"Conversion failed: {str(exc)[:500]}")

@app.get("/api/jobs/{job_id}/download")
def download_project(job_id: str):
    if not job_id.isalnum() or len(job_id) > 32:
        raise HTTPException(status_code=400, detail="Invalid job id")
    path = (WORKSPACE_DIR / job_id / "springboot-project.zip").resolve()
    if WORKSPACE_DIR.resolve() not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Generated project ZIP not found. Run conversion first.")
    return FileResponse(path, media_type="application/zip", filename=f"springboot-migrated-{job_id}.zip")

@app.get("/api/jobs/{job_id}/report")
def conversion_report(job_id: str):
    if not job_id.isalnum() or len(job_id) > 32:
        raise HTTPException(status_code=400, detail="Invalid job id")
    path = WORKSPACE_DIR / job_id / "conversion.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Conversion report not found")
    return json.loads(path.read_text(encoding="utf-8"))

@app.get("/api/jobs")
def list_jobs():
    items = []
    if WORKSPACE_DIR.exists():
        for job_dir in sorted(WORKSPACE_DIR.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not job_dir.is_dir() or not job_dir.name.isalnum():
                continue
            ap = job_dir / "analysis.json"
            if not ap.is_file():
                continue
            try:
                analysis = json.loads(ap.read_text(encoding="utf-8"))
                cp = job_dir / "conversion.json"
                conversion = json.loads(cp.read_text(encoding="utf-8")) if cp.is_file() else None
                items.append({
                    "job_id": job_dir.name,
                    "repository_url": analysis.get("repository_url"),
                    "source_filename": analysis.get("source_filename"),
                    "input_type": analysis.get("input_type", "git_repository"),
                    "status": conversion.get("status") if conversion else analysis.get("status", "analysis_completed"),
                    "project_type": analysis.get("project_type"),
                    "cloud_provider": conversion.get("cloud_provider") if conversion else None
                })
            except Exception:
                continue
    return {"jobs": items[:50]}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    if not job_id.isalnum() or len(job_id) > 32:
        raise HTTPException(status_code=400, detail="Invalid job id")
    path = WORKSPACE_DIR / job_id / "analysis.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Job not found")
    return json.loads(path.read_text(encoding="utf-8"))
