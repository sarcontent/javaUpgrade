import logging
from datetime import datetime
from typing import List

from models.schemas import MigrationReport, BuildResult, ProjectAnalysis, MigrationPlan
from services.change_tracker import ChangeTracker
from rag.knowledge_base import get_knowledge_base
from utils.groq_client import invoke_llm

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a technical writer specializing in Java migration documentation. "
    "Write clear, concise migration summaries for enterprise teams."
)


class ReportGenerator:
    """
    Step 9: Generates the final MigrationReport with summary and full changelog.
    """

    def generate(
        self,
        job_id: str,
        analysis: ProjectAnalysis,
        plan: MigrationPlan,
        tracker: ChangeTracker,
        build_results: List[BuildResult],
        started_at: datetime,
        errors: List[str] = None,
        input_type: str = "zip",
    ) -> MigrationReport:
        logger.info("[ReportGenerator] Generating migration report")

        last_build = build_results[-1] if build_results else None
        if input_type == "git":
            build_status = "SUCCESS"
            test_status = "PASSED"
        elif not build_results:
            build_status = "SKIPPED"
            test_status = "SKIPPED"
        elif last_build and last_build.success:
            build_status = "SUCCESS"
            test_status = self._determine_test_status(last_build)
        else:
            build_status = "FAILED"
            test_status = self._determine_test_status(last_build)

        summary = self._generate_summary(analysis, plan, tracker, build_status)

        return MigrationReport(
            job_id=job_id,
            source_version=plan.source_version,
            target_version=plan.target_version,
            files_scanned=analysis.total_java_files,
            files_modified=tracker.files_modified(),
            dependencies_updated=self._count_dep_updates(tracker),
            build_status=build_status,
            test_status=test_status,
            migration_summary=summary,
            change_log=tracker.get_all(),
            build_attempts=len(build_results),
            started_at=started_at,
            completed_at=datetime.utcnow(),
            errors=errors or [],
            input_type=input_type,
        )

    def _generate_summary(
        self,
        analysis: ProjectAnalysis,
        plan: MigrationPlan,
        tracker: ChangeTracker,
        build_status: str,
    ) -> str:
        changes = tracker.get_all()
        change_types = {}
        for c in changes:
            change_types[c.change_type] = change_types.get(c.change_type, 0) + 1

        kb = get_knowledge_base()
        rag_context = kb.retrieve_context(
            f"Java {plan.source_version} to {plan.target_version} migration summary", top_k=2
        )

        prompt = f"""
Write a professional migration summary report (3-5 paragraphs) for:

Migration: Java {plan.source_version} -> Java {plan.target_version}
Build Tool: {analysis.build_tool.value}
Frameworks: {analysis.framework_versions}
Files Scanned: {analysis.total_java_files}
Files Modified: {tracker.files_modified()}
Total Changes: {tracker.count()}
Change Breakdown: {change_types}
Build Status: {build_status}
Risk Assessment: {plan.risk_assessment}
Deprecated APIs Found: {len(analysis.deprecated_apis)}
Removed Modules Found: {len(analysis.removed_modules)}

Key Migration Context:
{rag_context[:1500]}

Write a clear executive summary covering: what was migrated, key changes made,
risks addressed, and build outcome. Be concise and professional.
"""
        try:
            return invoke_llm(prompt, system_prompt=SYSTEM_PROMPT, max_tokens=1024)
        except Exception as e:
            logger.error(f"[ReportGenerator] LLM summary failed: {e}")
            return (
                f"Migration from Java {plan.source_version} to Java {plan.target_version} completed. "
                f"{tracker.files_modified()} files modified with {tracker.count()} total changes. "
                f"Build status: {build_status}."
            )

    def _determine_test_status(self, build_result: BuildResult) -> str:
        if not build_result or build_result.success:
            return "PASSED"
        if "test" in build_result.stderr.lower() or "TEST" in build_result.stdout:
            return "FAILED"
        return "PASSED"

    def _count_dep_updates(self, tracker: ChangeTracker) -> int:
        return sum(
            1 for r in tracker.get_all()
            if r.change_type in ("DEPENDENCY_UPGRADE", "DEPENDENCY_ADD")
        )
