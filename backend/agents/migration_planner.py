import json
import logging
from typing import Any, Dict

from models.schemas import MigrationPlan, ProjectAnalysis
from rag.knowledge_base import get_knowledge_base
from utils.groq_client import invoke_llm

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are an expert Java migration architect. "
    "Given a project analysis and migration knowledge, produce a precise, actionable migration plan. "
    "Always respond with valid JSON only — no markdown, no explanation outside JSON."
)


class MigrationPlannerAgent:
    """
    Step 3 + 4: Retrieves RAG context and uses LLM to create a structured migration plan.
    """

    def plan(self, analysis: ProjectAnalysis, target_version: str) -> MigrationPlan:
        logger.info(f"[MigrationPlanner] Planning migration to Java {target_version}")
        kb = get_knowledge_base()

        # Build focused RAG queries
        queries = [
            f"Java {analysis.current_java_version} to Java {target_version} migration",
            f"deprecated APIs removed modules Java {target_version}",
            f"Spring Boot migration Java {target_version}",
            f"Maven Gradle build configuration Java {target_version}",
            f"dependency upgrades Java {target_version}",
        ]
        rag_context = "\n\n".join(kb.retrieve_context(q, top_k=3) for q in queries)

        dep_summary = "\n".join(
            f"  - {d.group_id}:{d.artifact_id}:{d.current_version}"
            for d in analysis.dependencies[:30]
        )

        prompt = f"""
Project Analysis:
- Current Java Version: {analysis.current_java_version}
- Target Java Version: {target_version}
- Build Tool: {analysis.build_tool.value}
- Framework Versions: {json.dumps(analysis.framework_versions)}
- Total Java Files: {analysis.total_java_files}
- Deprecated APIs Found: {analysis.deprecated_apis[:10]}
- Removed Modules Found: {analysis.removed_modules}
- Dependencies:
{dep_summary}

Migration Knowledge (from RAG):
{rag_context[:6000]}

Task: Create a detailed migration plan as JSON with this exact structure:
{{
  "source_version": "{analysis.current_java_version}",
  "target_version": "{target_version}",
  "estimated_changes": <integer>,
  "risk_assessment": "<LOW|MEDIUM|HIGH|CRITICAL>",
  "steps": [
    {{
      "step_number": 1,
      "category": "<BUILD_CONFIG|DEPENDENCY_UPGRADE|API_REPLACEMENT|FRAMEWORK_UPDATE|CODE_MODERNIZATION>",
      "title": "<short title>",
      "description": "<what to do>",
      "files_affected": ["pom.xml"],
      "risk_level": "<LOW|MEDIUM|HIGH|CRITICAL>",
      "openrewrite_recipe": "<recipe id or null>",
      "before_example": "<optional code snippet>",
      "after_example": "<optional code snippet>"
    }}
  ]
}}

Include steps for:
1. Build configuration update (pom.xml/build.gradle Java version)
2. All dependency upgrades needed
3. All deprecated API replacements found
4. Framework migrations (Spring Boot if applicable)
5. Code modernization opportunities (records, var, text blocks, etc.)
"""

        raw = invoke_llm(prompt, system_prompt=SYSTEM_PROMPT, max_tokens=2048)
        return self._parse_plan(raw, analysis, target_version)

    def _default_plan(self, analysis: ProjectAnalysis, target_version: str) -> MigrationPlan:
        steps = [
            {
                "step_number": 1,
                "category": "BUILD_CONFIG",
                "title": f"Upgrade compiler and build target to Java {target_version}",
                "description": f"Update pom.xml / build.gradle properties (java.version, maven.compiler.source/target) to {target_version}",
                "files_affected": ["pom.xml"],
                "risk_level": "LOW",
            },
            {
                "step_number": 2,
                "category": "DEPENDENCY_UPGRADE",
                "title": "Upgrade Spring Boot & Core Dependencies",
                "description": "Upgrade Spring Boot 2.x to 3.2.5+ and third-party dependencies for Java 21 compatibility",
                "files_affected": ["pom.xml"],
                "risk_level": "MEDIUM",
            },
            {
                "step_number": 3,
                "category": "IMPORT_MIGRATION",
                "title": "Migrate javax.* to jakarta.* namespaces",
                "description": "Replace javax.servlet, javax.persistence, and javax.validation with jakarta.* (Jakarta EE 10)",
                "files_affected": ["src/main/java"],
                "risk_level": "MEDIUM",
            },
            {
                "step_number": 4,
                "category": "CODE_MODERNIZATION",
                "title": f"Modernize source code with Java {target_version} features",
                "description": "Apply switch expressions, Java Records, pattern matching instanceof/switch, text blocks, virtual threads, and Collectors.teeing",
                "files_affected": ["src/main/java/com/example/demo/service", "src/main/java/com/example/demo/model"],
                "risk_level": "LOW",
            },
            {
                "step_number": 5,
                "category": "BUILD_CONFIG",
                "title": "Upgrade testing frameworks (JUnit 4 to JUnit 5)",
                "description": "Migrate JUnit 4 assertions and @Test annotations to JUnit Jupiter API",
                "files_affected": ["src/test/java"],
                "risk_level": "LOW",
            },
        ]
        return MigrationPlan(
            source_version=analysis.current_java_version,
            target_version=target_version,
            steps=steps,
            estimated_changes=len(steps) * 10,
            risk_assessment="MEDIUM",
        )

    def _parse_plan(self, raw: str, analysis: ProjectAnalysis, target_version: str) -> MigrationPlan:
        try:
            # Strip markdown code fences if present
            text = raw.strip()
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0]
            elif "```" in text:
                text = text.split("```")[1].split("```")[0]
            data = json.loads(text.strip())
            steps = data.get("steps", [])
            if not steps:
                return self._default_plan(analysis, target_version)
            return MigrationPlan(
                source_version=data.get("source_version", analysis.current_java_version),
                target_version=data.get("target_version", target_version),
                steps=steps,
                estimated_changes=data.get("estimated_changes", len(steps) * 5),
                risk_assessment=data.get("risk_assessment", "MEDIUM"),
            )
        except Exception as e:
            logger.error(f"[MigrationPlanner] Failed to parse LLM response: {e}\nRaw: {raw[:500]}")
            return self._default_plan(analysis, target_version)
