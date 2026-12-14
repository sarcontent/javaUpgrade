"""Resolve stale Java imports after AI migration using the packages actually generated."""
from __future__ import annotations
import re
from pathlib import Path
from typing import Any

DECL_RE = re.compile(r"(?m)^\s*(?:public\s+|protected\s+|private\s+)?(?:abstract\s+|final\s+|static\s+)?(?:class|interface|enum|record|@interface)\s+(\w+)")
IMPORT_RE = re.compile(r"(?m)^(\s*import\s+)(static\s+)?([\w.*]+)(\s*;)")
PACKAGE_RE = re.compile(r"(?m)^\s*package\s+([\w.]+)\s*;")


def resolve_package_references(project: Path) -> dict[str, Any]:
    java_files = list((project / "src/main/java").rglob("*.java")) if (project / "src/main/java").exists() else []
    class_map: dict[str, list[str]] = {}
    package_set: set[str] = set()
    for path in java_files:
        source = path.read_text(encoding="utf-8", errors="replace")
        pkg = PACKAGE_RE.search(source)
        package = pkg.group(1) if pkg else ""
        if package:
            package_set.add(package)
        for match in DECL_RE.finditer(source):
            class_map.setdefault(match.group(1), []).append(package)

    changed_files: list[str] = []
    unresolved: list[dict[str, str]] = []
    for path in java_files:
        source = path.read_text(encoding="utf-8", errors="replace")
        original = source

        def replace_import(match: re.Match[str]) -> str:
            prefix, static, imported, suffix = match.groups()
            if static:
                return match.group(0)
            if imported.endswith(".*"):
                old_package = imported[:-2]
                if old_package.startswith("com.empresa.struts"):
                    leaf = old_package.rsplit(".", 1)[-1].lower()
                    aliases = {"models": {"model", "models", "dto"}, "model": {"model", "models", "dto"},
                               "dao": {"dao", "repository", "repositories"}, "actions": {"controller", "controllers"}}
                    candidates = sorted(p for p in package_set if p.startswith("com.migrated") and
                                        p.rsplit(".", 1)[-1].lower() in aliases.get(leaf, {leaf}))
                    if len(candidates) == 1:
                        return prefix + (static or "") + candidates[0] + ".*" + suffix
                    unresolved.append({"file": path.relative_to(project).as_posix(), "reference": imported,
                                       "reason": "No unique generated package matches this wildcard import."})
                return match.group(0)
            simple = imported.rsplit(".", 1)[-1]
            # Rewrite legacy Struts application imports only; leave Java/Spring/external imports untouched.
            if imported.startswith("com.empresa.struts."):
                packages = sorted(set(class_map.get(simple, [])))
                if len(packages) == 1 and packages[0]:
                    return prefix + packages[0] + "." + simple + suffix
                reason = "Referenced class was not generated." if not packages else "Class name maps to multiple generated packages."
                unresolved.append({"file": path.relative_to(project).as_posix(), "reference": imported, "reason": reason})
            return match.group(0)

        source = IMPORT_RE.sub(replace_import, source)
        # Also rewrite fully-qualified references outside import statements when unambiguous.
        for old in re.findall(r"com\.empresa\.struts\.(?:[\w]+\.)*([A-Z]\w*)", source):
            packages = sorted(set(class_map.get(old, [])))
            if len(packages) == 1 and packages[0]:
                source = re.sub(r"com\.empresa\.struts\.(?:[\w]+\.)*" + re.escape(old) + r"\b",
                                packages[0] + "." + old, source)
        if source != original:
            path.write_text(source, encoding="utf-8")
            changed_files.append(path.relative_to(project).as_posix())

    return {"status": "updated" if changed_files else ("unresolved" if unresolved else "unchanged"),
            "updated_files": changed_files, "unresolved_references": unresolved,
            "generated_class_count": sum(len(v) for v in class_map.values())}
