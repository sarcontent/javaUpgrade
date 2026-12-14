import json
from openai import OpenAI
from app.config import OPENAI_API_KEY, OPENAI_MODEL, OPENAI_BASE_URL

SYSTEM_PROMPT = '''You are Agent 1: a senior Java modernization analyst. Analyze only the supplied repository inventory and excerpts.
Do not claim to have inspected files that are not supplied. Do not invent dependencies or framework behavior.
Return valid JSON only, with this schema:
{
  "summary": "string",
  "detected_struts_version": "string or unknown",
  "architecture_observations": ["string"],
  "component_mappings": [{"source_component":"string","target_component":"string","strategy":"string","confidence":"high|medium|low","evidence":["file/path"]}],
  "dependency_actions": [{"dependency":"string","action":"keep|replace|remove|investigate","reason":"string"}],
  "risks": [{"severity":"high|medium|low","description":"string","evidence":["file/path"],"mitigation":"string"}],
  "manual_review": ["string"],
  "recommended_migration_order": ["string"]
}
Use conservative confidence. If evidence is insufficient, say so explicitly. Never output executable code.'''

def create_migration_plan(inventory: dict, excerpts: list[dict]) -> dict:
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is not configured. Copy .env.example to .env and set the key.")
    client_args = {"api_key": OPENAI_API_KEY}
    if OPENAI_BASE_URL:
        client_args["base_url"] = OPENAI_BASE_URL
    client = OpenAI(**client_args)
    user_payload = {"inventory": inventory, "representative_excerpts": excerpts}
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        temperature=0.1,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)}
        ],
    )
    content = response.choices[0].message.content or "{}"
    return json.loads(content)

def collect_excerpts(root, inventory, max_files=18, max_chars_each=4500):
    candidates = []
    preferred = inventory.get("struts_configuration_files", []) + inventory.get("web_xml_files", []) + inventory.get("build_files", [])
    preferred += inventory.get("action_class_candidates", [])[:8] + inventory.get("action_form_candidates", [])[:5]
    seen = set()
    for rel in preferred:
        if rel in seen:
            continue
        seen.add(rel)
        path = root / rel
        try:
            if path.is_file() and path.stat().st_size <= 100_000:
                candidates.append({"file": rel, "content": path.read_text(encoding="utf-8", errors="replace")[:max_chars_each]})
        except OSError:
            pass
        if len(candidates) >= max_files:
            break
    return candidates
