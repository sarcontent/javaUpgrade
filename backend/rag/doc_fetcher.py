"""
Fetches official Java and Spring release notes / migration guides
from their canonical URLs and converts them into RAG-ready document chunks.
Falls back to static migration_docs.py if any fetch fails.
"""

import re
import logging
import requests
from bs4 import BeautifulSoup
from typing import List, Dict

logger = logging.getLogger(__name__)

TIMEOUT = 15

# Official sources — (id_prefix, title, url, css_selectors_to_extract)
OFFICIAL_SOURCES = [
    {
        "id": "official_jdk11_migrate",
        "title": "JDK 11 Migration Guide (Official Oracle)",
        "url": "https://docs.oracle.com/en/java/javase/11/migrate/index.html",
        "tags": ["java11", "migration"],
    },
    {
        "id": "official_jdk17_migrate",
        "title": "JDK 17 Migration Guide (Official Oracle)",
        "url": "https://docs.oracle.com/en/java/javase/17/migrate/index.html",
        "tags": ["java17", "migration"],
    },
    {
        "id": "official_jdk21_migrate",
        "title": "JDK 21 Migration Guide (Official Oracle)",
        "url": "https://docs.oracle.com/en/java/javase/21/migrate/index.html",
        "tags": ["java21", "migration"],
    },
    {
        "id": "official_jdk11_relnotes",
        "title": "Java 11 Release Notes (Official Oracle)",
        "url": "https://www.oracle.com/java/technologies/javase/11-relnote-issues.html",
        "tags": ["java11", "release-notes"],
    },
    {
        "id": "official_jdk17_relnotes",
        "title": "Java 17 Release Notes (Official Oracle)",
        "url": "https://www.oracle.com/java/technologies/javase/17-relnote-issues.html",
        "tags": ["java17", "release-notes"],
    },
    {
        "id": "official_jdk21_relnotes",
        "title": "Java 21 Release Notes (Official Oracle)",
        "url": "https://www.oracle.com/java/technologies/javase/21-relnote-issues.html",
        "tags": ["java21", "release-notes"],
    },
    {
        "id": "official_sb3_migration",
        "title": "Spring Boot 3.0 Migration Guide (Official)",
        "url": "https://raw.githubusercontent.com/spring-projects/spring-boot/main/spring-boot-project/spring-boot-docs/src/docs/asciidoc/migration-guide/spring-boot-3.0-migration-guide.adoc",
        "tags": ["spring-boot", "migration"],
        "raw_text": True,
    },
    {
        "id": "official_sb32_relnotes",
        "title": "Spring Boot 3.2 Release Notes (Official)",
        "url": "https://raw.githubusercontent.com/spring-projects/spring-boot/main/spring-boot-project/spring-boot-docs/src/docs/asciidoc/release-notes/spring-boot-3.2-release-notes.adoc",
        "tags": ["spring-boot", "release-notes"],
        "raw_text": True,
    },
    {
        "id": "official_openjdk_jep_loom",
        "title": "JEP 444: Virtual Threads (Project Loom)",
        "url": "https://openjdk.org/jeps/444",
        "tags": ["java21", "virtual-threads"],
    },
    {
        "id": "official_openjdk_jep_records",
        "title": "JEP 395: Records",
        "url": "https://openjdk.org/jeps/395",
        "tags": ["java16", "records"],
    },
    {
        "id": "official_openjdk_jep_sealed",
        "title": "JEP 409: Sealed Classes",
        "url": "https://openjdk.org/jeps/409",
        "tags": ["java17", "sealed-classes"],
    },
    {
        "id": "official_openjdk_jep_pattern_switch",
        "title": "JEP 441: Pattern Matching for Switch",
        "url": "https://openjdk.org/jeps/441",
        "tags": ["java21", "pattern-matching"],
    },
    {
        "id": "official_openjdk_jep_sequenced",
        "title": "JEP 431: Sequenced Collections",
        "url": "https://openjdk.org/jeps/431",
        "tags": ["java21", "collections"],
    },
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; JavaMigrationAgent/1.0; +https://github.com/java-migration-agent)"
}


def _clean_text(text: str, max_chars: int = 3000) -> str:
    """Normalize whitespace and truncate to max_chars."""
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = text.strip()
    if len(text) > max_chars:
        # Try to cut at a sentence boundary
        cut = text[:max_chars].rfind(". ")
        text = text[: cut + 1 if cut > max_chars * 0.7 else max_chars] + " [truncated]"
    return text


def _fetch_html(url: str) -> str:
    """Fetch URL and extract meaningful text via BeautifulSoup."""
    resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Remove nav, footer, scripts, styles
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
        tag.decompose()

    # Prefer main content containers
    for selector in ["main", "article", "#content", ".content", "#main-content", ".documentation"]:
        container = soup.select_one(selector)
        if container:
            return _clean_text(container.get_text(separator="\n"))

    return _clean_text(soup.get_text(separator="\n"))


def _fetch_raw(url: str) -> str:
    """Fetch plain text / AsciiDoc content."""
    resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    # Strip AsciiDoc markup minimally
    text = resp.text
    text = re.sub(r"^=+\s*", "", text, flags=re.MULTILINE)   # headings
    text = re.sub(r"\[\[.*?\]\]", "", text)                    # anchors
    text = re.sub(r"NOTE:|TIP:|WARNING:|IMPORTANT:", "", text) # admonitions
    text = re.sub(r"`([^`]+)`", r"\1", text)                   # inline code
    return _clean_text(text)


def _chunk_text(doc_id: str, title: str, text: str, tags: List[str], chunk_size: int = 1500) -> List[Dict]:
    """Split long documents into overlapping chunks for better RAG retrieval."""
    if len(text) <= chunk_size:
        return [{"id": doc_id, "title": title, "content": text, "source": "official", "tags": tags}]

    chunks = []
    words = text.split()
    chunk_words = chunk_size // 6  # ~6 chars per word average
    overlap = chunk_words // 5

    i = 0
    idx = 0
    while i < len(words):
        chunk = " ".join(words[i: i + chunk_words])
        chunks.append({
            "id": f"{doc_id}_chunk{idx}",
            "title": f"{title} (part {idx + 1})",
            "content": chunk,
            "source": "official",
            "tags": tags,
        })
        i += chunk_words - overlap
        idx += 1

    return chunks


def fetch_official_docs() -> List[Dict]:
    """
    Fetch all official sources. Returns list of document dicts.
    Skips any source that fails (network error, 403, etc.) and logs a warning.
    """
    all_docs: List[Dict] = []
    success = 0
    failed = 0

    for source in OFFICIAL_SOURCES:
        try:
            logger.info(f"[DocFetcher] Fetching: {source['url']}")
            if source.get("raw_text"):
                text = _fetch_raw(source["url"])
            else:
                text = _fetch_html(source["url"])

            if len(text.strip()) < 100:
                logger.warning(f"[DocFetcher] Too little content from {source['url']}, skipping")
                failed += 1
                continue

            chunks = _chunk_text(source["id"], source["title"], text, source.get("tags", []))
            all_docs.extend(chunks)
            success += 1
            logger.info(f"[DocFetcher] OK: {source['title']} -> {len(chunks)} chunk(s)")

        except Exception as e:
            logger.warning(f"[DocFetcher] Failed to fetch {source['url']}: {e}")
            failed += 1

    logger.info(f"[DocFetcher] Done: {success} sources fetched, {failed} failed, {len(all_docs)} total chunks")
    return all_docs
