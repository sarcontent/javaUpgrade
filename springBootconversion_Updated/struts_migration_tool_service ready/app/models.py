from pydantic import BaseModel, Field, HttpUrl
from typing import Any, Literal

class MigrationRequest(BaseModel):
    repository_url: HttpUrl = Field(..., description="Public Git repository URL")

class AnalysisResult(BaseModel):
    job_id: str
    repository_url: str
    local_path: str
    project_type: str
    inventory: dict[str, Any]
    migration_plan: dict[str, Any] | None = None
    llm_used: bool = False
    warnings: list[str] = []


class ConversionRequest(BaseModel):
    cloud_provider: Literal["aws", "gcp"] = Field("aws", description="Cloud provider deployment files to generate")
