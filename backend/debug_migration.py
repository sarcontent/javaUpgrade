import asyncio, sys, logging
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s",
                    handlers=[logging.FileHandler("debug_migration.log", encoding="utf-8"),
                               logging.StreamHandler(sys.stdout)])

from services.migration_orchestrator import MigrationOrchestrator
from utils.config import get_settings
from pathlib import Path

settings = get_settings()
orch = MigrationOrchestrator()
job_id = orch.create_job()
print("job_id:", job_id)

ws = Path(settings.workspace_dir) / job_id / "project"
ws.mkdir(parents=True, exist_ok=True)
(ws / "Main.java").write_text('''public class Main {
    static class Student {
        private String name;
        private int age;
        private String course;
        public Student(String name, int age, String course) {
            this.name = name; this.age = age; this.course = course;
        }
        public String getName() { return name; }
        public int getAge() { return age; }
        public String getCourse() { return course; }
    }
    public static void main(String[] args) {
        Student student = new Student("Raju", 22, "AIML");
        String level;
        switch (student.getCourse()) {
            case "AIML": level = "Artificial Intelligence"; break;
            case "CSE": level = "Computer Science"; break;
            default: level = "Other Course";
        }
        System.out.println("Name: " + student.getName());
        System.out.println("Age: " + student.getAge());
        System.out.println("Course: " + level);
    }
}''', encoding="utf-8")

asyncio.run(orch.run_migration(job_id, None, None, "21", None))
job = orch.get_job(job_id)
print("STATUS:", job.status)
print("ERROR:", job.error)
print("REPORT:", "YES" if job.report else "NONE")
if job.report:
    print("files_scanned:", job.report.files_scanned)
    print("files_modified:", job.report.files_modified)
    print("changes:", len(job.report.change_log))
