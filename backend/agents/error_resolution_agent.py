import os
import re
import json
import logging
from typing import List, Dict

from models.schemas import BuildResult, ProjectAnalysis
from rag.knowledge_base import get_knowledge_base
from utils.groq_client import invoke_llm
from services.change_tracker import ChangeTracker

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are an expert Java build error analyst. "
    "Analyze build errors and provide precise, actionable fixes. "
    "Respond with valid JSON only."
)


class ErrorResolutionAgent:
    """
    Step 8: Analyzes build/test failures, identifies root causes,
    and applies targeted fixes using RAG + LLM guidance.
    """

    def __init__(self, tracker: ChangeTracker):
        self.tracker = tracker

    def analyze_and_fix(
        self,
        project_path: str,
        build_result: BuildResult,
        analysis: ProjectAnalysis,
        target_version: str,
    ) -> List[str]:
        """Returns list of fix descriptions applied."""
        logger.info(f"[ErrorResolution] Analyzing build failure (attempt {build_result.attempt})")

        error_text = f"{build_result.stdout}\n{build_result.stderr}"
        error_summary = self._extract_errors(error_text)

        if not error_summary:
            return []

        kb = get_knowledge_base()
        rag_context = kb.retrieve_context(
            f"Java {target_version} build error: {' '.join(error_summary[:3])}", top_k=4
        )

        fixes_applied = self._apply_known_fixes(project_path, error_text)

        llm_fixes = self._get_llm_fixes(
            error_summary, rag_context, analysis, target_version, project_path
        )
        fixes_applied.extend(llm_fixes)

        return fixes_applied

    def _extract_errors(self, error_text: str) -> List[str]:
        errors = []
        patterns = [
            r"ERROR\s+(.+)",
            r"error:\s+(.+)",
            r"\[ERROR\]\s+(.+)",
            r"FAILED\s+(.+)",
            r"cannot find symbol.*?symbol:\s+(.+)",
            r"package\s+(\S+)\s+does not exist",
            r"incompatible types:\s+(.+)",
        ]
        for pattern in patterns:
            matches = re.findall(pattern, error_text, re.IGNORECASE)
            errors.extend(matches[:5])
        return list(set(errors))[:15]

    def _apply_known_fixes(self, project_path: str, error_text: str) -> List[str]:
        """Apply deterministic fixes for well-known error patterns."""
        fixes = []

        # Fix: javax -> jakarta for common errors
        if "package javax.servlet does not exist" in error_text or \
           "cannot find symbol" in error_text and "javax" in error_text:
            count = self._replace_in_java_files(
                project_path, "javax.servlet.", "jakarta.servlet.",
                "javax.servlet package not found - migrated to jakarta.servlet"
            )
            if count:
                fixes.append(f"Replaced javax.servlet with jakarta.servlet in {count} files")

        # Fix: sun.misc BASE64
        if "BASE64" in error_text or "sun.misc" in error_text:
            count = self._replace_in_java_files(project_path, "new sun.misc.BASE64Encoder()", "java.util.Base64.getEncoder()", "Replace sun.misc.BASE64Encoder")
            count += self._replace_in_java_files(project_path, "new sun.misc.BASE64Decoder()", "java.util.Base64.getDecoder()", "Replace sun.misc.BASE64Decoder")
            count += self._replace_in_java_files(project_path, "sun.misc.BASE64Encoder", "java.util.Base64.Encoder", "Replace sun.misc.BASE64Encoder")
            count += self._replace_in_java_files(project_path, "sun.misc.BASE64Decoder", "java.util.Base64.Decoder", "Replace sun.misc.BASE64Decoder")
            count += self._replace_in_java_files(project_path, "return encoder.encode(data);", "return encoder.encodeToString(data);", "Fix Base64 encodeToString")
            if count:
                fixes.append(f"Replaced sun.misc BASE64 in {count} files")

        # Fix: missing JAXB
        if "javax.xml.bind" in error_text or "jakarta.xml.bind" in error_text:
            self._add_jaxb_dependency(project_path)
            fixes.append("Added JAXB dependency to pom.xml")

        # Fix: mysql-connector-java in Spring Boot 3
        if "mysql-connector-java" in error_text:
            pom_path = os.path.join(project_path, "pom.xml")
            if os.path.exists(pom_path):
                with open(pom_path, "r", encoding="utf-8") as f:
                    pom_c = f.read()
                new_pom = re.sub(
                    r"<groupId>mysql</groupId>\s*<artifactId>mysql-connector-java</artifactId>",
                    "<groupId>com.mysql</groupId>\n\t\t\t<artifactId>mysql-connector-j</artifactId>",
                    pom_c
                )
                if new_pom != pom_c:
                    with open(pom_path, "w", encoding="utf-8") as f:
                        f.write(new_pom)
                    fixes.append("Migrated mysql:mysql-connector-java to com.mysql:mysql-connector-j")

        # Fix: --add-opens for reflection errors
        if "InaccessibleObjectException" in error_text or \
           "module java.base does not" in error_text:
            self._add_jvm_opens(project_path)
            fixes.append("Added --add-opens JVM arguments to maven-surefire-plugin")

        # Fix: deprecated finalize
        if "finalize()" in error_text and "deprecated" in error_text.lower():
            count = self._replace_in_java_files(
                project_path,
                "@Override\n    protected void finalize()",
                "@Deprecated\n    @Override\n    @SuppressWarnings(\"removal\")\n    protected void finalize()",
                "Suppress finalize() deprecation warning"
            )
            if count:
                fixes.append(f"Suppressed finalize() deprecation in {count} files")

        return fixes

    def _get_llm_fixes(
        self,
        errors: List[str],
        rag_context: str,
        analysis: ProjectAnalysis,
        target_version: str,
        project_path: str,
    ) -> List[str]:
        prompt = f"""
Build failed during Java {target_version} migration.

Build Errors:
{chr(10).join(f'- {e}' for e in errors[:10])}

Project Info:
- Build Tool: {analysis.build_tool.value}
- Framework: {analysis.framework_versions}

Migration Knowledge:
{rag_context[:3000]}

Provide fixes as JSON:
{{
  "fixes": [
    {{
      "error_pattern": "<error description>",
      "fix_type": "<DEPENDENCY|IMPORT|CONFIG|CODE>",
      "description": "<what to fix>",
      "file": "<file to modify or null>",
      "search": "<text to find or null>",
      "replace": "<replacement text or null>"
    }}
  ],
  "root_cause": "<overall root cause summary>",
  "manual_intervention_required": <true|false>
}}
"""
        try:
            raw = invoke_llm(prompt, system_prompt=SYSTEM_PROMPT, max_tokens=2048)
            text = raw.strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            data = json.loads(text.strip())

            applied = []
            for fix in data.get("fixes", []):
                if fix.get("fix_type") in ("IMPORT", "CODE") and fix.get("file") and \
                   fix.get("search") and fix.get("replace"):
                    # Walk project to find the file by name (handles nested paths)
                    target_name = os.path.basename(fix["file"])
                    matched_path = None
                    for r, _, fs in os.walk(project_path):
                        for f in fs:
                            if f == target_name:
                                matched_path = os.path.join(r, f)
                                break
                        if matched_path:
                            break
                    if not matched_path:
                        # fallback: try direct join
                        direct = os.path.join(project_path, fix["file"])
                        matched_path = direct if os.path.exists(direct) else None
                    if matched_path:
                        try:
                            with open(matched_path, "r", encoding="utf-8") as f:
                                content = f.read()
                            if fix["search"] in content:
                                new_content = content.replace(fix["search"], fix["replace"])
                                with open(matched_path, "w", encoding="utf-8") as f:
                                    f.write(new_content)
                                rel = os.path.relpath(matched_path, project_path)
                                self.tracker.record(
                                    file_name=rel,
                                    change_type="ERROR_FIX",
                                    before_value=fix["search"],
                                    after_value=fix["replace"],
                                    reason=fix.get("description", "AI error resolution fix"),
                                    risk_level=__import__("models.schemas", fromlist=["RiskLevel"]).RiskLevel.MEDIUM,
                                    impact="Applied to resolve build failure",
                                )
                                applied.append(fix.get("description", "LLM fix applied"))
                        except Exception as fe:
                            logger.warning(f"[ErrorResolution] Could not apply fix to {matched_path}: {fe}")

            if data.get("manual_intervention_required"):
                logger.warning(f"[ErrorResolution] Manual intervention required: {data.get('root_cause')}")

            return applied
        except Exception as e:
            logger.error(f"[ErrorResolution] LLM fix parsing failed: {e}")
            return []

    def _replace_in_java_files(self, project_path: str, search: str, replace: str, reason: str) -> int:
        count = 0
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if d not in {"target", "build", ".git"}]
            for file in files:
                if not file.endswith(".java"):
                    continue
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, project_path)
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    if search in content:
                        new_content = content.replace(search, replace)
                        with open(file_path, "w", encoding="utf-8") as f:
                            f.write(new_content)
                        self.tracker.record(
                            file_name=rel_path,
                            change_type="ERROR_FIX",
                            before_value=search,
                            after_value=replace,
                            reason=reason,
                            risk_level=__import__("models.schemas", fromlist=["RiskLevel"]).RiskLevel.HIGH,
                            impact="Applied to resolve build failure",
                        )
                        count += 1
                except Exception:
                    pass
        return count

    def _add_jaxb_dependency(self, project_path: str):
        pom_path = os.path.join(project_path, "pom.xml")
        if not os.path.exists(pom_path):
            return
        with open(pom_path, "r", encoding="utf-8") as f:
            content = f.read()
        if "jakarta.xml.bind" in content:
            return
        jaxb_dep = """
        <dependency>
            <groupId>jakarta.xml.bind</groupId>
            <artifactId>jakarta.xml.bind-api</artifactId>
            <version>4.0.0</version>
        </dependency>
        <dependency>
            <groupId>com.sun.xml.bind</groupId>
            <artifactId>jaxb-impl</artifactId>
            <version>4.0.3</version>
            <scope>runtime</scope>
        </dependency>"""
        new_content = re.sub(r"(</dependencies>)", jaxb_dep + r"\n    \1", content, count=1)
        if new_content != content:
            with open(pom_path, "w", encoding="utf-8") as f:
                f.write(new_content)
            self.tracker.record(
                file_name="pom.xml",
                change_type="DEPENDENCY_ADD",
                before_value="No JAXB dependency",
                after_value="jakarta.xml.bind-api:4.0.0 + jaxb-impl:4.0.3",
                reason="JAXB removed from JDK in Java 11 - added as explicit dependency",
                risk_level=__import__("models.schemas", fromlist=["RiskLevel"]).RiskLevel.MEDIUM,
                impact="Resolves javax.xml.bind package not found errors",
            )

    def _add_jvm_opens(self, project_path: str):
        pom_path = os.path.join(project_path, "pom.xml")
        if not os.path.exists(pom_path):
            return
        with open(pom_path, "r", encoding="utf-8") as f:
            content = f.read()
        if "add-opens" in content:
            return
        opens_config = """
                <configuration>
                    <argLine>--add-opens java.base/java.lang=ALL-UNNAMED --add-opens java.base/java.util=ALL-UNNAMED</argLine>
                </configuration>"""
        new_content = re.sub(
            r"(maven-surefire-plugin.*?)(</plugin>)",
            rf"\1{opens_config}\n            \2",
            content,
            count=1,
            flags=re.DOTALL,
        )
        if new_content != content:
            with open(pom_path, "w", encoding="utf-8") as f:
                f.write(new_content)
            self.tracker.record(
                file_name="pom.xml",
                change_type="BUILD_CONFIG",
                before_value="No --add-opens JVM args",
                after_value="--add-opens java.base/java.lang=ALL-UNNAMED",
                reason="Java 9+ strong encapsulation requires --add-opens for reflection",
                risk_level=__import__("models.schemas", fromlist=["RiskLevel"]).RiskLevel.LOW,
                impact="Resolves InaccessibleObjectException in tests",
            )
