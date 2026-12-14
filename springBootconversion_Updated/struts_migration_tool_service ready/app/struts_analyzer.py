from pathlib import Path
import re
import xml.etree.ElementTree as ET

TEXT_SUFFIXES = {".java", ".xml", ".properties", ".yml", ".yaml", ".jsp", ".tag", ".html", ".json", ".sql", ".gradle", ".txt"}
MAX_TEXT_FILE_BYTES = 1_000_000

def _read_text(path: Path) -> str:
    try:
        if path.stat().st_size > MAX_TEXT_FILE_BYTES:
            return ""
        return path.read_text(encoding="utf-8", errors="replace")
    except (OSError, UnicodeError):
        return ""

def analyze_repository(root: Path) -> dict:
    files = [p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts]
    relative_paths = [p.relative_to(root).as_posix() for p in files]
    by_ext: dict[str, int] = {}
    for path in files:
        ext = path.suffix.lower() or "[no extension]"
        by_ext[ext] = by_ext.get(ext, 0) + 1

    java_files, jsp_files = [], []
    action_classes, form_classes = [], []
    struts_configs, web_configs, build_files = [], [], []
    dependency_hints = set()
    jar_files = [rel for rel in relative_paths if rel.lower().endswith(".jar") and not any(x in rel.split("/") for x in {".git", "target", "node_modules"})]
    mapping_hints = []

    for path in files:
        rel = path.relative_to(root).as_posix()
        name = path.name.lower()
        if path.suffix.lower() == ".java":
            java_files.append(rel)
        if path.suffix.lower() in {".jsp", ".tag"}:
            jsp_files.append(rel)
        if name == "struts.xml" or name.startswith("struts-"):
            struts_configs.append(rel)
        if name == "web.xml":
            web_configs.append(rel)
        if name in {"pom.xml", "build.gradle", "build.gradle.kts"}:
            build_files.append(rel)

        content = _read_text(path) if path.suffix.lower() in TEXT_SUFFIXES else ""
        if not content:
            continue
        if path.suffix.lower() == ".java":
            if re.search(r"extends\s+(?:org\.apache\.struts\.[\w.]*\.)?Action", content) or "ActionSupport" in content or "ActionMapping" in content:
                action_classes.append(rel)
            if "ActionForm" in content or "ValidatorForm" in content or "DynaActionForm" in content:
                form_classes.append(rel)
        if path.suffix.lower() == ".xml":
            if "struts" in content.lower():
                mapping_hints.append({"file": rel, "hint": "Contains the word 'struts'; inspect for framework configuration."})
            if name == "pom.xml":
                for dep in re.findall(r"<artifactId>\s*([^<]+)\s*</artifactId>", content):
                    if any(k in dep.lower() for k in ("struts", "spring", "hibernate", "servlet", "jdbc", "log4j")):
                        dependency_hints.add(dep.strip())

    struts_xml_details = []
    for rel in struts_configs:
        p = root / rel
        try:
            tree = ET.parse(p)
            names = []
            for node in tree.iter():
                if node.tag.split("}")[-1] in {"action", "package", "result", "interceptor", "interceptor-ref"}:
                    names.append({"element": node.tag.split("}")[-1], "name": node.attrib.get("name"), "class": node.attrib.get("class"), "type": node.attrib.get("type")})
            struts_xml_details.append({"file": rel, "elements": names[:300]})
        except (ET.ParseError, OSError) as exc:
            struts_xml_details.append({"file": rel, "parse_error": str(exc)})

    return {
        "file_count": len(files),
        "extension_counts": dict(sorted(by_ext.items())),
        "java_file_count": len(java_files),
        "java_files": java_files[:500],
        "jsp_file_count": len(jsp_files),
        "jsp_files": jsp_files[:300],
        "action_class_candidates": action_classes[:300],
        "action_form_candidates": form_classes[:300],
        "struts_configuration_files": struts_configs,
        "struts_xml_details": struts_xml_details,
        "web_xml_files": web_configs,
        "build_files": build_files,
        "dependency_hints": sorted(dependency_hints),
        "jar_file_count": len(jar_files),
        "jar_files": jar_files[:1000],
        "configuration_hints": mapping_hints[:100],
        "limits": ["Static heuristics only; candidate lists require review.", "Binary files are inventoried but not sent to the LLM."]
    }
