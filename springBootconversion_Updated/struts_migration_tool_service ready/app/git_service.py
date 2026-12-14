from pathlib import Path
from urllib.parse import urlparse
import re
import subprocess
import uuid

from app.config import WORKSPACE_DIR

ALLOWED_SCHEMES = {"https", "http", "ssh", "git"}

def validate_repository_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in ALLOWED_SCHEMES:
        raise ValueError("Repository URL must use https://, http://, ssh://, or git://.")
    if not parsed.netloc:
        raise ValueError("Repository URL is missing a host.")
    if parsed.username or parsed.password:
        raise ValueError("Do not embed credentials in the repository URL. Use a credential manager for private repositories.")
    if parsed.scheme in {"http", "git"}:
        raise ValueError("For this prototype, use HTTPS or SSH. Plain HTTP/Git transport is disabled.")

def _normalize_github_url(url: str) -> str:
    """Strip /tree/<branch>/ and /blob/<branch>/ suffixes that GitHub adds in the browser UI."""
    # e.g. https://github.com/user/repo/tree/master/ -> https://github.com/user/repo
    url = url.rstrip("/")
    url = re.sub(r"/(tree|blob)/[^/]+(/.*)?$", "", url)
    # Ensure .git suffix for cleaner clone
    if re.match(r"https?://github\.com/[^/]+/[^/]+$", url) and not url.endswith(".git"):
        url = url + ".git"
    return url


def clone_repository(url: str) -> tuple[str, Path]:
    url = _normalize_github_url(url)
    validate_repository_url(url)
    job_id = uuid.uuid4().hex[:12]
    destination = (WORKSPACE_DIR / job_id / "source").resolve()
    destination.parent.mkdir(parents=True, exist_ok=False)
    try:
        # No shell=True: URL is passed as a single argument, not interpreted by a shell.
        result = subprocess.run(
            ["git", "clone", "--depth", "1", "--", url, str(destination)],
            capture_output=True, text=True, timeout=120, check=False
        )
        if result.returncode != 0:
            raise RuntimeError("git clone failed: " + (result.stderr.strip() or result.stdout.strip())[-2000:])
        # Remove repository metadata from the analysis copy to avoid accidentally exposing it in output.
        return job_id, destination
    except Exception:
        # Keep the job directory for troubleshooting, but callers should not expose its contents.
        raise
