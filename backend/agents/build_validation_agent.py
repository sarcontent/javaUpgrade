import os
import subprocess
import shutil
import logging
from models.schemas import BuildResult, BuildTool

logger = logging.getLogger(__name__)

BUILD_TIMEOUT = 600  # 10 minutes


def _get_mvn() -> str:
    """Locate mvn executable, checking PATH and common Windows install locations."""
    found = shutil.which("mvn")
    if found:
        return found
    candidates = [
        r"C:\Program Files\Apache\maven\bin\mvn.cmd",
        r"C:\Program Files\Apache Maven\bin\mvn.cmd",
        r"C:\maven\bin\mvn.cmd",
        r"C:\tools\maven\bin\mvn.cmd",
    ]
    # Scan common base dirs for any apache-maven-* or maven folder
    for base in [r"C:\Program Files", r"C:\Program Files (x86)", "C:\\"]:
        if os.path.isdir(base):
            for entry in os.listdir(base):
                if "maven" in entry.lower():
                    candidate = os.path.join(base, entry, "bin", "mvn.cmd")
                    if os.path.exists(candidate):
                        return candidate
    for c in candidates:
        if os.path.exists(c):
            return c
    return "mvn"


def _get_java_home() -> str | None:
    """Return JAVA_HOME if set, otherwise locate JDK 21 automatically."""
    java_home = os.environ.get("JAVA_HOME")
    if java_home and os.path.exists(java_home):
        return java_home
    # Scan for any jdk-21* folder under common install bases
    for base in [r"C:\Program Files\Java", r"C:\Program Files\Eclipse Adoptium",
                 r"C:\Program Files\Microsoft", r"C:\Program Files\BellSoft"]:
        if os.path.isdir(base):
            for entry in sorted(os.listdir(base), reverse=True):
                if entry.lower().startswith("jdk-21"):
                    return os.path.join(base, entry)
    return None


class BuildValidationAgent:
    """
    Step 7: Executes the project build and tests using mvn clean verify.
    Attempt 1: compile + skip tests (fast feedback).
    Attempt 2+: full verify including tests.
    """

    def validate(self, project_path: str, build_tool: BuildTool, attempt: int = 1) -> BuildResult:
        logger.info(f"[BuildValidation] Attempt {attempt} - {build_tool.value}")

        if build_tool == BuildTool.MAVEN:
            return self._run_maven(project_path, attempt)
        elif build_tool == BuildTool.GRADLE:
            return self._run_gradle(project_path, attempt)
        else:
            return BuildResult(
                success=False, command="unknown", stdout="",
                stderr="Unknown build tool", exit_code=-1, attempt=attempt,
            )

    def _run_maven(self, project_path: str, attempt: int) -> BuildResult:
        mvn = _get_mvn()
        logger.info(f"[BuildValidation] mvn resolved to: {mvn}")
        # attempt 1: compile only for fast feedback; attempt 2+: full verify with tests
        if attempt == 1:
            cmd = [mvn, "clean", "verify", "-DskipTests=true", "--no-transfer-progress", "-e"]
        else:
            cmd = [mvn, "clean", "verify", "--no-transfer-progress", "-e"]
        logger.info(f"[BuildValidation] Running: {' '.join(cmd)}")
        return self._execute(cmd, project_path, attempt)

    def _run_gradle(self, project_path: str, attempt: int) -> BuildResult:
        gradlew = os.path.join(project_path, "gradlew")
        gradle_cmd = gradlew if os.path.exists(gradlew) else (shutil.which("gradle") or "gradle")
        cmd = [gradle_cmd, "clean", "build"] if attempt == 1 else [gradle_cmd, "clean", "build", "test"]
        return self._execute(cmd, project_path, attempt)

    def _execute(self, cmd: list, project_path: str, attempt: int) -> BuildResult:
        command_str = " ".join(cmd)
        # Build environment: inherit system env, override JAVA_HOME to JDK 21
        env = os.environ.copy()
        java_home = _get_java_home()
        if java_home:
            env["JAVA_HOME"] = java_home
            env["PATH"] = os.path.join(java_home, "bin") + os.pathsep + env.get("PATH", "")
            logger.info(f"[BuildValidation] Using JAVA_HOME: {java_home}")
        # Ensure Maven's own bin dir is on PATH in case shutil.which missed it
        mvn_cmd = cmd[0]
        mvn_bin = os.path.dirname(mvn_cmd) if os.path.isabs(mvn_cmd) else None
        if mvn_bin:
            env["PATH"] = mvn_bin + os.pathsep + env.get("PATH", "")
        try:
            result = subprocess.run(
                cmd,
                cwd=project_path,
                capture_output=True,
                text=True,
                timeout=BUILD_TIMEOUT,
                env=env,
                shell=(os.name == "nt"),  # required on Windows for .cmd files
            )
            success = result.returncode == 0
            if success:
                logger.info(f"[BuildValidation] Build SUCCESS on attempt {attempt}")
            else:
                logger.warning(f"[BuildValidation] Build FAILED (exit {result.returncode}) on attempt {attempt}")
                # Log first meaningful error lines for quick diagnosis
                error_lines = [l for l in (result.stdout + result.stderr).splitlines() if "ERROR" in l or "error:" in l.lower()][:5]
                for line in error_lines:
                    logger.warning(f"[BuildValidation] {line.strip()}")
            return BuildResult(
                success=success,
                command=command_str,
                stdout=result.stdout[-8000:] if result.stdout else "",
                stderr=result.stderr[-8000:] if result.stderr else "",
                exit_code=result.returncode,
                attempt=attempt,
            )
        except subprocess.TimeoutExpired:
            return BuildResult(
                success=False, command=command_str, stdout="",
                stderr=f"Build timed out after {BUILD_TIMEOUT}s",
                exit_code=-1, attempt=attempt,
            )
        except FileNotFoundError:
            return BuildResult(
                success=False, command=command_str, stdout="",
                stderr=f"Build tool not found: {cmd[0]}",
                exit_code=-1, attempt=attempt,
            )
        except Exception as e:
            return BuildResult(
                success=False, command=command_str, stdout="",
                stderr=str(e), exit_code=-1, attempt=attempt,
            )
