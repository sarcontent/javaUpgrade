import sys, asyncio, traceback
sys.path.insert(0, '.')

from utils.config import get_settings
get_settings.cache_clear()

from services.migration_orchestrator import MigrationOrchestrator

async def test():
    o = MigrationOrchestrator()
    job_id = o.create_job()
    print('job created:', job_id, flush=True)
    await o.run_migration(job_id, '../sample-java8-project.zip', None, '21')
    job = o.get_job(job_id)
    print('STATUS:', job.status, flush=True)
    print('STEP:', job.current_step, flush=True)
    print('ERROR:', job.error, flush=True)

asyncio.run(test())
