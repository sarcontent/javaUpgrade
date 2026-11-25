import os
import re
import logging
from typing import List, Dict, Tuple
from models.schemas import ProjectAnalysis

logger = logging.getLogger(__name__)

# Known deprecated/removed APIs by Java version
DEPRECATED_API_PATTERNS = {
    "java.util.Date": "Use java.time.LocalDate or java.time.Instant",
    "sun.misc.BASE64Encoder": "Use java.util.Base64",
    "sun.misc.BASE64Decoder": "Use java.util.Base64",
    "javax.xml.bind": "Removed in Java 11 - use jakarta.xml.bind or add JAXB dependency",
    "javax.activation": "Removed in Java 11 - add jakarta.activation dependency",
    "javax.annotation": "Removed in Java 11 - add jakarta.annotation dependency",
    "com.sun.": "Internal Sun API - avoid usage",
    "finalize()": "Deprecated in Java 9, removed in Java 18",
    "Thread.stop()": "Deprecated - use interrupt()",
    "Thread.suspend()": "Deprecated - use wait/notify",
    "Thread.resume()": "Deprecated - use wait/notify",
    "SecurityManager": "Deprecated in Java 17, removed in Java 18",
    "Applet": "Deprecated in Java 9, removed in Java 17",
    "Observer": "Deprecated in Java 9",
    "Observable": "Deprecated in Java 9",
    "new Integer(": "Use Integer.valueOf() or autoboxing",
    "new Long(": "Use Long.valueOf() or autoboxing",
    "new Double(": "Use Double.valueOf() or autoboxing",
    "new Boolean(": "Use Boolean.valueOf()",
    "Runtime.exec(": "Consider ProcessBuilder for better control",
}

REMOVED_MODULES = {
    "java.se.ee": "Removed in Java 11",
    "java.corba": "Removed in Java 11",
    "java.transaction": "Removed in Java 11",
    "java.xml.bind": "Removed in Java 11",
    "java.xml.ws": "Removed in Java 11",
    "java.xml.ws.annotation": "Removed in Java 11",
    "jdk.xml.bind": "Removed in Java 11",
    "jdk.xml.ws": "Removed in Java 11",
}


class ProjectAnalysisAgent:
    """
    Step 2: Performs deep code analysis to identify deprecated APIs,
    removed modules, dependency incompatibilities, and build issues.
    """

    def analyze(self, project_path: str, analysis: ProjectAnalysis) -> ProjectAnalysis:
        logger.info(f"[ProjectAnalysisAgent] Deep analysis of: {project_path}")

        deprecated_apis, removed_modules = self._scan_source_files(project_path)
        analysis.deprecated_apis = deprecated_apis
        analysis.removed_modules = removed_modules

        return analysis

    def _scan_source_files(self, project_path: str) -> Tuple[List[str], List[str]]:
        deprecated_found = set()
        removed_found = set()

        for root, dirs, files in os.walk(project_path):
            # Skip build/target directories
            dirs[:] = [d for d in dirs if d not in {"target", "build", ".git", "node_modules", ".gradle"}]

            for file in files:
                if not (file.endswith(".java") or file.endswith(".txt")):
                    continue
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()

                    for api, reason in DEPRECATED_API_PATTERNS.items():
                        if api in content:
                            deprecated_found.add(f"{api} in {os.path.relpath(file_path, project_path)}: {reason}")

                    for module, reason in REMOVED_MODULES.items():
                        if module in content:
                            removed_found.add(f"{module}: {reason}")

                except Exception as e:
                    logger.warning(f"Could not read {file_path}: {e}")

        return list(deprecated_found), list(removed_found)
