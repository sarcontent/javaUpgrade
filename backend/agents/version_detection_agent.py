import os
import re
import logging
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Any, Optional
from models.schemas import BuildTool, ProjectAnalysis, DependencyInfo

logger = logging.getLogger(__name__)


class VersionDetectionAgent:
    """
    Step 1: Detects current Java version, build tool, framework versions,
    and all dependencies from the project.
    """

    def analyze(self, project_path: str) -> ProjectAnalysis:
        logger.info(f"[VersionDetectionAgent] Analyzing: {project_path}")
        build_tool = self._detect_build_tool(project_path)
        java_version = "unknown"
        framework_versions: Dict[str, str] = {}
        dependencies: list = []
        total_java_files = self._count_java_files(project_path)

        if build_tool == BuildTool.MAVEN:
            java_version, framework_versions, dependencies = self._parse_pom(project_path)
        elif build_tool == BuildTool.GRADLE:
            java_version, framework_versions, dependencies = self._parse_gradle(project_path)

        if java_version == "unknown":
            java_version = self._detect_java_version_from_source(project_path)

        # Normalize legacy Maven notation: 1.8 -> 8, 1.7 -> 7, etc.
        if re.match(r'^1\.\d$', java_version):
            java_version = java_version.split('.')[1]

        return ProjectAnalysis(
            current_java_version=java_version,
            build_tool=build_tool,
            framework_versions=framework_versions,
            dependencies=dependencies,
            total_java_files=total_java_files,
            total_source_files=total_java_files,
            project_structure=self._get_project_structure(project_path),
        )

    def _detect_build_tool(self, project_path: str) -> BuildTool:
        if os.path.exists(os.path.join(project_path, "pom.xml")):
            return BuildTool.MAVEN
        if (os.path.exists(os.path.join(project_path, "build.gradle")) or
                os.path.exists(os.path.join(project_path, "build.gradle.kts"))):
            return BuildTool.GRADLE
        return BuildTool.UNKNOWN

    def _parse_pom(self, project_path: str):
        pom_path = os.path.join(project_path, "pom.xml")
        java_version = "unknown"
        framework_versions: Dict[str, str] = {}
        dependencies = []

        try:
            tree = ET.parse(pom_path)
            root = tree.getroot()
            ns = {"m": "http://maven.apache.org/POM/4.0.0"}

            # Detect Java version from properties
            props = root.find("m:properties", ns)
            if props is not None:
                for tag in ["m:java.version", "m:maven.compiler.source", "m:maven.compiler.target"]:
                    el = props.find(tag, ns)
                    if el is not None and el.text:
                        java_version = el.text.strip()
                        break

            # Detect from compiler plugin config
            if java_version == "unknown":
                for plugin in root.iter("{http://maven.apache.org/POM/4.0.0}plugin"):
                    artifact = plugin.find("{http://maven.apache.org/POM/4.0.0}artifactId")
                    if artifact is not None and artifact.text == "maven-compiler-plugin":
                        config = plugin.find(".//{http://maven.apache.org/POM/4.0.0}source")
                        if config is not None and config.text:
                            java_version = config.text.strip()

            # Parse dependencies
            for dep in root.iter("{http://maven.apache.org/POM/4.0.0}dependency"):
                group = dep.find("{http://maven.apache.org/POM/4.0.0}groupId")
                artifact = dep.find("{http://maven.apache.org/POM/4.0.0}artifactId")
                version = dep.find("{http://maven.apache.org/POM/4.0.0}version")

                if group is not None and artifact is not None:
                    g = group.text or ""
                    a = artifact.text or ""
                    v = version.text if version is not None else "unknown"

                    # Detect Spring Boot version
                    if "spring-boot" in a:
                        framework_versions["spring-boot"] = v or "unknown"
                    if "spring-framework" in g or "spring-core" in a:
                        framework_versions["spring-framework"] = v or "unknown"

                    dependencies.append(DependencyInfo(
                        group_id=g,
                        artifact_id=a,
                        current_version=v or "unknown",
                        recommended_version="",
                        reason="",
                    ))

            # Check parent for Spring Boot version
            parent = root.find("m:parent", ns)
            if parent is not None:
                parent_artifact = parent.find("m:artifactId", ns)
                parent_version = parent.find("m:version", ns)
                if parent_artifact is not None and "spring-boot" in (parent_artifact.text or ""):
                    framework_versions["spring-boot"] = parent_version.text if parent_version is not None else "unknown"

        except Exception as e:
            logger.error(f"Error parsing pom.xml: {e}")

        return java_version, framework_versions, dependencies

    def _parse_gradle(self, project_path: str):
        gradle_file = os.path.join(project_path, "build.gradle")
        if not os.path.exists(gradle_file):
            gradle_file = os.path.join(project_path, "build.gradle.kts")

        java_version = "unknown"
        framework_versions: Dict[str, str] = {}
        dependencies = []

        try:
            with open(gradle_file, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()

            # Detect Java version
            for pattern in [
                r"sourceCompatibility\s*=\s*['\"]?(\d+)['\"]?",
                r"JavaVersion\.VERSION_(\d+)",
                r"javaVersion\s*=\s*['\"]?(\d+)['\"]?",
            ]:
                match = re.search(pattern, content)
                if match:
                    java_version = match.group(1)
                    break

            # Detect Spring Boot
            sb_match = re.search(r"spring-boot['\"].*?['\"](\d+\.\d+\.\d+)", content)
            if sb_match:
                framework_versions["spring-boot"] = sb_match.group(1)

            # Parse dependencies
            dep_pattern = re.findall(
                r"(?:implementation|compile|api|testImplementation)\s+['\"]([^'\"]+)['\"]", content
            )
            for dep_str in dep_pattern:
                parts = dep_str.split(":")
                if len(parts) >= 2:
                    dependencies.append(DependencyInfo(
                        group_id=parts[0],
                        artifact_id=parts[1],
                        current_version=parts[2] if len(parts) > 2 else "unknown",
                        recommended_version="",
                        reason="",
                    ))

        except Exception as e:
            logger.error(f"Error parsing build.gradle: {e}")

        return java_version, framework_versions, dependencies

    def _detect_java_version_from_source(self, project_path: str) -> str:
        """Fallback: scan Java source files for version hints."""
        for root, _, files in os.walk(project_path):
            for file in files:
                if not (file.endswith(".java") or file.endswith(".txt")):
                    continue
                    try:
                        with open(os.path.join(root, file), "r", encoding="utf-8", errors="ignore") as f:
                            content = f.read(2000)
                        if "var " in content and "record " in content:
                            return "16+"
                        if "var " in content:
                            return "10+"
                        if "Optional" in content or "Stream" in content:
                            return "8"
                    except Exception:
                        pass
        return "8"

    def _count_java_files(self, project_path: str) -> int:
        count = 0
        for _, _, files in os.walk(project_path):
            count += sum(1 for f in files if f.endswith(".java") or f.endswith(".txt"))
        return count

    def _get_project_structure(self, project_path: str) -> Dict[str, Any]:
        structure: Dict[str, Any] = {}
        for item in os.listdir(project_path):
            full_path = os.path.join(project_path, item)
            if os.path.isdir(full_path) and not item.startswith("."):
                structure[item] = "directory"
            elif os.path.isfile(full_path):
                structure[item] = "file"
        return structure
