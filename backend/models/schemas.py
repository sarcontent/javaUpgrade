from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class BuildTool(str, Enum):
    MAVEN = "maven"
    GRADLE = "gradle"
    UNKNOWN = "unknown"


class MigrationStatus(str, Enum):
    PENDING = "pending"
    ANALYZING = "analyzing"
    PLANNING = "planning"
    TRANSFORMING = "transforming"
    AWAITING_REVIEW = "awaiting_review"
    VALIDATING = "validating"
    FIXING = "fixing"
    COMPLETED = "completed"
    FAILED = "failed"


class ChangeRecord(BaseModel):
    file_name: str
    change_type: str
    before_value: str
    after_value: str
    reason: str
    risk_level: RiskLevel
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    impact: str = ""
    line_number: int = 0
    method_name: str = ""
    file_path: str = ""


class DependencyInfo(BaseModel):
    group_id: str
    artifact_id: str
    current_version: str
    recommended_version: str
    reason: str


class ProjectAnalysis(BaseModel):
    current_java_version: str
    build_tool: BuildTool
    framework_versions: Dict[str, str] = {}
    dependencies: List[DependencyInfo] = []
    deprecated_apis: List[str] = []
    removed_modules: List[str] = []
    total_java_files: int = 0
    total_source_files: int = 0
    project_structure: Dict[str, Any] = {}


class MigrationPlan(BaseModel):
    source_version: str
    target_version: str
    steps: List[Dict[str, Any]] = []
    estimated_changes: int = 0
    risk_assessment: str = ""


class BuildResult(BaseModel):
    success: bool
    command: str
    stdout: str
    stderr: str
    exit_code: int
    attempt: int = 1


class MigrationReport(BaseModel):
    job_id: str
    source_version: str
    target_version: str
    files_scanned: int
    files_modified: int
    dependencies_updated: int
    build_status: str
    test_status: str
    migration_summary: str
    change_log: List[ChangeRecord] = []
    build_attempts: int = 0
    started_at: datetime
    completed_at: Optional[datetime] = None
    errors: List[str] = []
    input_type: str = "zip"


class SmokeTestResult(BaseModel):
    ran: bool = False
    success: bool = False
    output: str = ""
    exit_code: int = -1


class ReviewData(BaseModel):
    checkpoint: str          # "post_transform" | "build_failed" | "build_passed"
    message: str
    changes_summary: List[Dict[str, Any]] = []
    build_output: str = ""
    smoke_test: Optional["SmokeTestResult"] = None



class MigrationRequest(BaseModel):
    target_java_version: str = "21"
    project_path: Optional[str] = None
    git_url: Optional[str] = None


class MigrationJobStatus(BaseModel):
    job_id: str
    status: MigrationStatus
    progress: int = 0
    current_step: str = ""
    message: str = ""
    report: Optional[MigrationReport] = None
    error: Optional[str] = None
    review_data: Optional[ReviewData] = None
    input_type: str = "zip"  # "zip" | "git" | "file"
