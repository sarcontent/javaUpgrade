"""Evidence-based dependency reconciliation for migrated Spring Boot projects."""
from __future__ import annotations
import hashlib, re, shutil, xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

# Curated coordinates. Review versions against the target application's Java 17 policy.
PACKAGE_DEPENDENCIES = {
 "com.google.gson":("com.google.code.gson","gson","2.13.2"),
 "org.apache.commons.lang3":("org.apache.commons","commons-lang3","3.18.0"),
 "org.apache.commons.io":("commons-io","commons-io","2.19.0"),
 "org.apache.commons.codec":("commons-codec","commons-codec","1.19.0"),
 "org.apache.commons.text":("org.apache.commons","commons-text","1.13.1"),
 "org.apache.commons.collections4":("org.apache.commons","commons-collections4","4.5.0"),
 "org.jsoup":("org.jsoup","jsoup","1.21.2"),
 "com.squareup.okhttp3":("com.squareup.okhttp3","okhttp","4.12.0"),
 "okhttp3":("com.squareup.okhttp3","okhttp","4.12.0"),
 "org.yaml.snakeyaml":("org.yaml","snakeyaml","2.5"),
 "com.google.common":("com.google.guava","guava","33.4.8-jre"),
 "com.fasterxml.jackson":("com.fasterxml.jackson.core","jackson-databind","2.19.2"),
 "org.json":("org.json","json","20250517"),
 "org.dom4j":("org.dom4j","dom4j","2.1.4"),
 "org.jdom2":("org.jdom","jdom2","2.0.6.1"),
 "org.apache.http":("org.apache.httpcomponents","httpclient","4.5.14"),
 "org.apache.hc":("org.apache.httpcomponents.client5","httpclient5","5.5"),
 "org.apache.poi":("org.apache.poi","poi-ooxml","5.4.1"),
 "org.apache.pdfbox":("org.apache.pdfbox","pdfbox","3.0.5"),
 "com.opencsv":("com.opencsv","opencsv","5.10"),
 "org.postgresql":("org.postgresql","postgresql","42.7.7"),
 "com.mysql":("com.mysql","mysql-connector-j","9.3.0"),
 "oracle.jdbc":("com.oracle.database.jdbc","ojdbc11","23.8.0.25.04"),
 "com.microsoft.sqlserver":("com.microsoft.sqlserver","mssql-jdbc","12.10.1.jre11"),
 "org.mariadb":("org.mariadb.jdbc","mariadb-java-client","3.5.3"),
 "redis.clients":("org.springframework.boot","spring-boot-starter-data-redis","3.5.6"),
 "org.springframework.data.redis":("org.springframework.boot","spring-boot-starter-data-redis","3.5.6"),
 "org.apache.kafka":("org.springframework.kafka","spring-kafka","3.3.7"),
 "com.rabbitmq":("org.springframework.boot","spring-boot-starter-amqp","3.5.6"),
 "software.amazon.awssdk":("software.amazon.awssdk","s3","2.31.54"),
 "com.amazonaws":("com.amazonaws","aws-java-sdk-s3","1.12.787"),
 "com.google.cloud":("com.google.cloud","google-cloud-storage","2.56.0"),
 "org.apache.tika":("org.apache.tika","tika-core","3.2.1"),
 "com.jcraft.jsch":("com.github.mwiede","jsch","0.2.24"),
 "net.sf.jasperreports":("net.sf.jasperreports","jasperreports","7.0.3"),
}
JAR_DEPENDENCIES = {
 "gson":("com.google.code.gson","gson","2.13.2"),
 "commons-lang3":("org.apache.commons","commons-lang3","3.18.0"),
 "commons-io":("commons-io","commons-io","2.19.0"),
 "commons-codec":("commons-codec","commons-codec","1.19.0"),
 "commons-collections4":("org.apache.commons","commons-collections4","4.5.0"),
 "jsoup":("org.jsoup","jsoup","1.21.2"),
 "okhttp":("com.squareup.okhttp3","okhttp","4.12.0"),
 "snakeyaml":("org.yaml","snakeyaml","2.5"),
 "guava":("com.google.guava","guava","33.4.8-jre"),
 "jackson-databind":("com.fasterxml.jackson.core","jackson-databind","2.19.2"),
 "jackson-core":("com.fasterxml.jackson.core","jackson-core","2.19.2"),
 "jackson-annotations":("com.fasterxml.jackson.core","jackson-annotations","2.19.2"),
 "httpclient":("org.apache.httpcomponents","httpclient","4.5.14"),
 "httpclient5":("org.apache.httpcomponents.client5","httpclient5","5.5"),
 "log4j-api":("org.apache.logging.log4j","log4j-api","2.24.3"),
 "log4j-core":("org.apache.logging.log4j","log4j-core","2.24.3"),
 "postgresql":("org.postgresql","postgresql","42.7.7"),
 "mysql-connector":("com.mysql","mysql-connector-j","9.3.0"),
 "ojdbc":("com.oracle.database.jdbc","ojdbc11","23.8.0.25.04"),
 "poi-ooxml":("org.apache.poi","poi-ooxml","5.4.1"),
 "pdfbox":("org.apache.pdfbox","pdfbox","3.0.5"),
 "dom4j":("org.dom4j","dom4j","2.1.4"),
 "opencsv":("com.opencsv","opencsv","5.10"),
}
BUILT_IN_PREFIXES = ("java.","javax.crypto.","javax.naming.","javax.net.","javax.sql.","javax.swing.","javax.tools.","javax.xml.parsers.","javax.xml.transform.","javax.xml.validation.","javax.xml.xpath.","javax.management.","javax.security.","javax.sound.","javax.print.","javax.imageio.","javax.annotation.processing.","javax.lang.model.","jakarta.","jdk.","sun.","org.springframework.","org.springdoc.","io.swagger.","org.slf4j.","ch.qos.logback.","com.fasterxml.jackson.","org.junit.","org.mockito.","org.hamcrest.")
IMPORT_RE = re.compile(r"(?m)^\s*import\s+(?:static\s+)?([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*)\s*;")
MISSING_PACKAGE_RE = re.compile(r"package\s+([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*)\s+does not exist")
OBSOLETE = {"struts","struts-core","struts2-core","struts2-convention-plugin","struts2-json-plugin","struts2-spring-plugin","servlet-api","javax.servlet-api","jsp-api","javax.servlet.jsp-api"}

def _ns(root):
    uri = root.tag.split("}")[0].strip("{") if "}" in root.tag else ""
    return {"m":uri} if uri else {}
def _tag(name,ns): return f"{{{ns['m']}}}{name}" if ns else name
def _read_pom(path):
    root=ET.parse(path).getroot(); ns=_ns(root); return root,ns
def _pom_dependencies(path):
    root,ns=_read_pom(path); found=set()
    for d in root.findall(".//"+_tag("dependencies",ns)+"/"+_tag("dependency",ns)):
        g=d.find(_tag("groupId",ns)); a=d.find(_tag("artifactId",ns))
        if g is not None and a is not None and g.text and a.text: found.add((g.text.strip(),a.text.strip()))
    return found
def _append(pom,deps):
    existing=_pom_dependencies(pom); additions=[d for d in deps if (d[0],d[1]) not in existing]
    if not additions:return []
    xml=pom.read_text(encoding="utf-8")
    if not re.search(r"</dependencies\s*>",xml): raise ValueError("pom.xml has no closing dependencies element")
    blocks=["    <dependency>\n      <groupId>%s</groupId>\n      <artifactId>%s</artifactId>\n      <version>%s</version>\n    </dependency>"%d for d in additions]
    xml=re.sub(r"</dependencies\s*>","\n"+"\n".join(blocks)+"\n  </dependencies>",xml,count=1)
    ET.fromstring(xml); pom.write_text(xml,encoding="utf-8")
    return [":".join(d) for d in additions]
def _source_poms(source):
    result=[]; notes=[]
    if not source:return result,notes
    for p in source.rglob("pom.xml"):
        if any(x in {".git","target","node_modules"} for x in p.parts):continue
        try:
            root,ns=_read_pom(p)
            for d in root.findall(".//"+_tag("dependencies",ns)+"/"+_tag("dependency",ns)):
                def val(k):
                    e=d.find(_tag(k,ns)); return e.text.strip() if e is not None and e.text else ""
                g,a,v=val("groupId"),val("artifactId"),val("version")
                if not g or not a:continue
                if "struts" in a.lower() or a.lower() in OBSOLETE or a in {"spring-webmvc","spring-context","spring-beans","spring-core"}:
                    notes.append(f"Skipped legacy framework/API dependency {g}:{a}; review Spring Boot 3 replacement.")
                elif v and not v.startswith("${"):result.append((g,a,v))
                else:notes.append(f"Not copied automatically: {g}:{a} has missing or unresolved version.")
        except Exception as e:notes.append(f"Could not parse {p}: {e}")
    return list(dict.fromkeys(result)),notes
def _jar_match(p):
    name=p.stem.lower()
    for k in sorted(JAR_DEPENDENCIES,key=len,reverse=True):
        if k in name:return JAR_DEPENDENCIES[k]
    return None
def _unknown_jar(project,jar,source):
    artifact=re.sub(r"[^a-z0-9.-]+","-",jar.stem.lower()).strip("-.")[:70] or "legacy-library"
    version="1.0-local"; group="legacy.local"
    d=project/"lib-repo"/"legacy"/"local"/artifact/version; d.mkdir(parents=True,exist_ok=True)
    target=f"{artifact}-{version}.jar"; shutil.copy2(jar,d/target)
    pom=f'<project xmlns="http://maven.apache.org/POM/4.0.0"><modelVersion>4.0.0</modelVersion><groupId>{group}</groupId><artifactId>{artifact}</artifactId><version>{version}</version><packaging>jar</packaging></project>'
    (d/f"{artifact}-{version}.pom").write_text(pom,encoding="utf-8")
    return group,artifact,version
def _add_file_repo(pom):
    xml=pom.read_text(encoding="utf-8")
    if "<id>project-local-legacy-libs</id>" not in xml:
        xml=xml.replace("</project>",'  <repositories><repository><id>project-local-legacy-libs</id><url>file://${project.basedir}/lib-repo</url></repository></repositories>\n</project>')
        ET.fromstring(xml); pom.write_text(xml,encoding="utf-8")
def reconcile_dependencies(project:Path,compiler_log:str="",source_root:Path|None=None)->dict[str,Any]:
    imports=set(MISSING_PACKAGE_RE.findall(compiler_log or ""))
    java=project/"src/main/java"
    if java.is_dir():
        for p in java.rglob("*.java"):
            try:imports.update(IMPORT_RE.findall(p.read_text(encoding="utf-8",errors="replace")))
            except OSError:pass
    required={}
    missing=set(MISSING_PACKAGE_RE.findall(compiler_log or ""))
    for package in imports:
        if package.startswith(BUILT_IN_PREFIXES):continue
        matches=[k for k in PACKAGE_DEPENDENCIES if package==k or package.startswith(k+".")]
        if matches:
            d=PACKAGE_DEPENDENCIES[max(matches,key=len)]; required[(d[0],d[1])]=d
        elif package in missing: pass
    source_deps,source_notes=_source_poms(source_root)
    for d in source_deps:required[(d[0],d[1])]=d
    jars=[]; local=[]
    if source_root:
        ignore={".git","target","node_modules",".venv","venv","__pycache__"}
        for jar in source_root.rglob("*.jar"):
            if any(x in ignore for x in jar.parts):continue
            mapped=_jar_match(jar)
            if mapped:
                required[(mapped[0],mapped[1])]=mapped
                jars.append({"file":jar.relative_to(source_root).as_posix(),"coordinate":":".join(mapped),"resolution":"curated_maven_mapping"})
            else:
                d=_unknown_jar(project,jar,source_root); local.append(d)
                jars.append({"file":jar.relative_to(source_root).as_posix(),"coordinate":":".join(d),"resolution":"project_local_repository","review_required":True})
    added=_append(project/"pom.xml",list(required.values())+local)
    if local:_add_file_repo(project/"pom.xml")
    present=_pom_dependencies(project/"pom.xml")
    already=[":".join(d) for d in required.values() if (d[0],d[1]) in present and ":".join(d) not in added]
    return {"status":"dependencies_added" if added else ("unresolved_imports" if missing else "no_changes"),
      "added_dependencies":added,"recognized_dependencies_already_present":already,
      "unresolved_missing_packages":sorted(missing),"imports_scanned":len(imports),
      "source_pom_dependencies_preserved":[":".join(x) for x in source_deps],
      "source_pom_notes":source_notes,"source_jars":jars,"local_jars_require_review":len(local),
      "catalogue_note":"Known packages/JARs use curated Maven coordinates. Unknown JARs are retained with local placeholder coordinates; verify transitive dependencies, versions, licensing and cloud portability."}
