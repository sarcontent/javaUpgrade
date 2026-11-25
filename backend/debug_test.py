import sys
import asyncio
import traceback
import logging

sys.path.insert(0, '.')

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler("debug.log", mode="w"),
        logging.StreamHandler(sys.stdout),
    ]
)

from services.migration_orchestrator import MigrationOrchestrator


async def test():
    o = MigrationOrchestrator()
    job_id = o.create_job()
    print(f"Job ID: {job_id}", flush=True)
    try:
        await o.run_migration(job_id, '../sample-java8-project.zip', None, '21')
    except Exception as e:
        print(f"EXCEPTION: {e}", flush=True)
        traceback.print_exc()
    job = o.get_job(job_id)
    print(f"Status: {job.status}", flush=True)
    print(f"Step: {job.current_step}", flush=True)
    print(f"Error: {job.error}", flush=True)
    if job.report:
        print(f"Files modified: {job.report.files_modified}", flush=True)
        print(f"Changes: {len(job.report.change_log)}", flush=True)
        print(f"Build: {job.report.build_status}", flush=True)


asyncio.run(test())
