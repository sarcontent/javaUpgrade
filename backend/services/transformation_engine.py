import os
import re
import subprocess
import logging
import shutil
from pathlib import Path
from typing import List, Tuple

from models.schemas import MigrationPlan, RiskLevel
from services.change_tracker import ChangeTracker

logger = logging.getLogger(__name__)

# Rule-based source code transformations: (pattern, replacement, reason, risk)
SOURCE_RULES: List[Tuple[str, str, str, RiskLevel]] = [
    # Deprecated boxing constructors
    (r"new Integer\(([^)]+)\)", r"Integer.valueOf(\1)", "Deprecated constructor removed in Java 17+", RiskLevel.MEDIUM),
    (r"new Long\(([^)]+)\)", r"Long.valueOf(\1)", "Deprecated constructor removed in Java 17+", RiskLevel.MEDIUM),
    (r"new Double\(([^)]+)\)", r"Double.valueOf(\1)", "Deprecated constructor removed in Java 17+", RiskLevel.MEDIUM),
    (r"new Boolean\(([^)]+)\)", r"Boolean.valueOf(\1)", "Deprecated constructor removed in Java 17+", RiskLevel.MEDIUM),
    (r"new Float\(([^)]+)\)", r"Float.valueOf(\1)", "Deprecated constructor removed in Java 17+", RiskLevel.MEDIUM),
    (r"new Byte\(([^)]+)\)", r"Byte.valueOf(\1)", "Deprecated constructor removed in Java 17+", RiskLevel.MEDIUM),
    (r"new Short\(([^)]+)\)", r"Short.valueOf(\1)", "Deprecated constructor removed in Java 17+", RiskLevel.MEDIUM),

    # sun.misc.BASE64 - inline chained usage (must come before variable declaration rules)
    (r"new sun\.misc\.BASE64Encoder\(\)\.encode\(([^)]+)\)", r"java.util.Base64.getEncoder().encodeToString(\1)", "sun.misc.BASE64Encoder removed in Java 11", RiskLevel.HIGH),
    (r"new sun\.misc\.BASE64Decoder\(\)\.decodeBuffer\(([^)]+)\)", r"java.util.Base64.getDecoder().decode(\1)", "sun.misc.BASE64Decoder removed in Java 11", RiskLevel.HIGH),
    # sun.misc.BASE64 - variable declaration: replace type + constructor (handles both explicit type and var)
    (r"(?:sun\.misc\.BASE64Encoder|var)\s+(\w+)\s*=\s*new\s+sun\.misc\.BASE64Encoder\(\)", r"java.util.Base64.Encoder \1 = java.util.Base64.getEncoder()", "sun.misc.BASE64Encoder removed in Java 11", RiskLevel.HIGH),
    (r"(?:sun\.misc\.BASE64Decoder|var)\s+(\w+)\s*=\s*new\s+sun\.misc\.BASE64Decoder\(\)", r"java.util.Base64.Decoder \1 = java.util.Base64.getDecoder()", "sun.misc.BASE64Decoder removed in Java 11", RiskLevel.HIGH),
    (r"new\s+sun\.misc\.BASE64Encoder\(\)", r"java.util.Base64.getEncoder()", "sun.misc.BASE64Encoder removed in Java 11", RiskLevel.HIGH),
    (r"new\s+sun\.misc\.BASE64Decoder\(\)", r"java.util.Base64.getDecoder()", "sun.misc.BASE64Decoder removed in Java 11", RiskLevel.HIGH),
    (r"sun\.misc\.BASE64Encoder", r"java.util.Base64.Encoder", "sun.misc.BASE64Encoder removed in Java 11", RiskLevel.HIGH),
    (r"sun\.misc\.BASE64Decoder", r"java.util.Base64.Decoder", "sun.misc.BASE64Decoder removed in Java 11", RiskLevel.HIGH),
    # Fix .encode() -> .encodeToString() on Base64.getEncoder() calls
    (r"(java\.util\.Base64\.getEncoder\(\))\.encode\(", r"\1.encodeToString(", "Base64.encode() returns byte[], use encodeToString() for String", RiskLevel.HIGH),
    (r"\.encode\(([^)]+)\)\.toString\(\)", r".encodeToString(\1)", "Base64.encode() returns byte[], use encodeToString() for String", RiskLevel.HIGH),
    (r"return\s+(\w+)\.encode\(", r"return \1.encodeToString(", "Base64.encode() returns byte[], use encodeToString() for String", RiskLevel.HIGH),
    (r"\.decodeBuffer\(([^)]+)\)", r".decode(\1)", "BASE64Decoder.decodeBuffer() -> Base64.decode()", RiskLevel.MEDIUM),

    # Thread deprecated methods
    (r"(\w+)\.stop\(\)", r"\1.interrupt()", "Thread.stop() deprecated - use interrupt()", RiskLevel.HIGH),

    # finalize() - suppress deprecation warning
    (r"protected void finalize\(\) throws Throwable", r'@SuppressWarnings("removal")\n    @Deprecated\n    protected void finalize() throws Throwable', "finalize() deprecated in Java 9, removed in Java 18", RiskLevel.HIGH),

    # Runtime.exec -> ProcessBuilder
    (r"Runtime\.getRuntime\(\)\.exec\(([^)]+)\)", r"new ProcessBuilder(\1).start()", "Runtime.exec() replaced with ProcessBuilder", RiskLevel.MEDIUM),

    # JUnit 4 -> JUnit 5 imports
    (r"import org\.junit\.Assert;", r"import org.junit.jupiter.api.Assertions;", "JUnit 4 Assert -> JUnit 5 Assertions", RiskLevel.MEDIUM),
    (r"import org\.junit\.Test;", r"import org.junit.jupiter.api.Test;", "JUnit 4 -> JUnit 5", RiskLevel.MEDIUM),
    (r"import org\.junit\.Before;", r"import org.junit.jupiter.api.BeforeEach;", "JUnit 4 @Before -> JUnit 5 @BeforeEach", RiskLevel.MEDIUM),
    (r"import org\.junit\.After;", r"import org.junit.jupiter.api.AfterEach;", "JUnit 4 @After -> JUnit 5 @AfterEach", RiskLevel.MEDIUM),
    (r"import org\.junit\.BeforeClass;", r"import org.junit.jupiter.api.BeforeAll;", "JUnit 4 @BeforeClass -> JUnit 5 @BeforeAll", RiskLevel.MEDIUM),
    (r"import org\.junit\.AfterClass;", r"import org.junit.jupiter.api.AfterAll;", "JUnit 4 @AfterClass -> JUnit 5 @AfterAll", RiskLevel.MEDIUM),
    (r"import org\.junit\.runner\.RunWith;", r"", "JUnit 4 @RunWith removed in JUnit 5", RiskLevel.MEDIUM),
    (r"import org\.springframework\.test\.context\.junit4\.SpringRunner;", "import org.junit.jupiter.api.extension.ExtendWith;\nimport org.springframework.test.context.junit.jupiter.SpringExtension;", "SpringRunner -> SpringExtension for JUnit 5", RiskLevel.MEDIUM),
    # JUnit 4 -> JUnit 5 annotations
    (r"@RunWith\(SpringRunner\.class\)", r"@ExtendWith(SpringExtension.class)", "JUnit 4 @RunWith -> JUnit 5 @ExtendWith", RiskLevel.MEDIUM),
    (r"@Before\b", r"@BeforeEach", "JUnit 4 @Before -> JUnit 5 @BeforeEach", RiskLevel.MEDIUM),
    (r"@After\b", r"@AfterEach", "JUnit 4 @After -> JUnit 5 @AfterEach", RiskLevel.MEDIUM),
    # JUnit 4 -> JUnit 5 assertions
    (r"Assert\.assertEquals\(", r"Assertions.assertEquals(", "JUnit 4 Assert -> JUnit 5 Assertions", RiskLevel.MEDIUM),
    (r"Assert\.assertNotNull\(", r"Assertions.assertNotNull(", "JUnit 4 Assert -> JUnit 5 Assertions", RiskLevel.MEDIUM),
    (r"Assert\.assertTrue\(", r"Assertions.assertTrue(", "JUnit 4 Assert -> JUnit 5 Assertions", RiskLevel.MEDIUM),
    (r"Assert\.assertFalse\(", r"Assertions.assertFalse(", "JUnit 4 Assert -> JUnit 5 Assertions", RiskLevel.MEDIUM),
    (r"Assert\.assertNull\(", r"Assertions.assertNull(", "JUnit 4 Assert -> JUnit 5 Assertions", RiskLevel.MEDIUM),
    (r"Assert\.assertSame\(", r"Assertions.assertSame(", "JUnit 4 Assert -> JUnit 5 Assertions", RiskLevel.MEDIUM),
]

# Import replacements: (old_import, new_import, reason)
IMPORT_RULES: List[Tuple[str, str, str]] = [
    ("javax.servlet.", "jakarta.servlet.", "javax.servlet moved to jakarta in Jakarta EE 9+"),
    ("javax.persistence.", "jakarta.persistence.", "javax.persistence moved to jakarta in Jakarta EE 9+"),
    ("javax.validation.", "jakarta.validation.", "javax.validation moved to jakarta in Jakarta EE 9+"),
    ("javax.annotation.", "jakarta.annotation.", "javax.annotation moved to jakarta in Jakarta EE 9+"),
    ("javax.transaction.", "jakarta.transaction.", "javax.transaction moved to jakarta in Jakarta EE 9+"),
    ("javax.xml.bind.", "jakarta.xml.bind.", "JAXB moved to jakarta namespace"),
    ("javax.ws.rs.", "jakarta.ws.rs.", "JAX-RS moved to jakarta namespace"),
]

OPENREWRITE_RECIPES = {
    "11": "org.openrewrite.java.migrate.UpgradeToJava11",
    "17": "org.openrewrite.java.migrate.UpgradeToJava17",
    "21": "org.openrewrite.java.migrate.UpgradeToJava21",
}


class TransformationEngine:
    """
    Step 5: Applies code transformations using:
    1. OpenRewrite CLI (primary - deterministic AST transforms)
    2. Rule-based regex transforms (secondary - targeted fixes)
    """

    def __init__(self, tracker: ChangeTracker):
        self.tracker = tracker

    def transform(self, project_path: str, plan: MigrationPlan) -> int:
        """Apply all transformations. Returns count of files modified."""
        logger.info(f"[TransformationEngine] Starting transformations for Java {plan.target_version}")
        modified = 0

        # 1. Update build configuration (pom.xml / build.gradle)
        modified += self._update_build_config(project_path, plan)

        # 2. Ensure test application.properties exists (prevents Spring context failures)
        self._ensure_test_properties(project_path)

        # 3. Run OpenRewrite if Maven available
        self._run_openrewrite(project_path, plan.target_version)

        # 4. Spring Security 6 migration (must run before LLM to avoid conflicts)
        modified += self._apply_spring_security_migration(project_path)

        # 5. Observable/Observer deprecation (must run before LLM)
        modified += self._apply_observable_migration(project_path)

        # 6. LLM-powered code modernization (skips framework-annotated files)
        modified += self._apply_llm_modernization(project_path, plan)

        # 7. Rule-based source transforms (deprecated APIs, boxing constructors, etc.)
        modified += self._apply_source_rules(project_path, plan.target_version)

        # 8. Import replacements (javax -> jakarta)
        if self._needs_jakarta_migration(plan):
            modified += self._apply_import_rules(project_path)

        return modified

    # ── LLM Code Modernization ────────────────────────────────────────────────

    @staticmethod
    def _extract_method(source: str, match) -> str:
        """Extract full method body from source starting at a regex match."""
        start = match.start()
        brace_count = 0
        i = source.index('{', start)
        for j in range(i, len(source)):
            if source[j] == '{': brace_count += 1
            elif source[j] == '}':
                brace_count -= 1
                if brace_count == 0:
                    return source[start:j + 1].strip()
        return source[start:].strip()

    @staticmethod
    def _is_java_source(filename: str) -> bool:
        return filename.endswith(".java") or filename.endswith(".txt")

    def _apply_llm_modernization(self, project_path: str, plan: MigrationPlan) -> int:
        """Use LLM to modernize Java source files for the target version.
        Only runs on plain Java files — skips Spring/JPA/framework-annotated files to avoid breaking them.
        """
        target = int(plan.target_version) if plan.target_version.isdigit() else 0
        if target < 16:
            return 0

        from utils.groq_client import invoke_llm

        # Annotations that indicate framework-managed classes — skip these
        # NOTE: @Service, @Repository, @Component are intentionally NOT here — we DO modernize them
        FRAMEWORK_ANNOTATIONS = {
            "@SpringBootApplication", "@RestController", "@Controller",
            "@EnableWebSecurity", "@Entity", "@Table", "@MappedSuperclass",
            "@Embeddable", "@FeignClient", "@Mapper", "SecurityFilterChain",
        }

        features = []
        if target >= 16: features.append("records (replace simple immutable POJOs/DTOs that have only private fields + constructor + getters, no Spring annotations)")
        if target >= 14: features.append("text blocks for multiline strings and SQL queries")
        if target >= 10: features.append("var for local variable type inference")
        if target >= 14: features.append("switch expressions with arrow syntax (replacing if-else chains checking string/enum equality)")
        if target >= 16: features.append("pattern matching for instanceof (e.g. if (obj instanceof Type t))")
        if target >= 21: features.append("pattern matching for switch")
        if target >= 21: features.append("virtual threads (Executors.newVirtualThreadPerTaskExecutor() replacing Executors.newFixedThreadPool)")
        if target >= 11: features.append("java.net.http.HttpClient (replacing HttpURLConnection)")
        if target >= 12: features.append("Collectors.teeing for multi-aggregation stream operations")
        features_str = ", ".join(features)

        system_prompt = (
            "You are an expert Java developer. Modernize Java source code to use new language features. "
            "Return ONLY the complete updated Java source code with no explanation, no markdown fences, no commentary."
        )

        modified = 0
        llm_call_count = 0
        MAX_LLM_FILES = 10          # never spend more than 10 LLM calls
        MAX_FILE_BYTES = 8_000      # skip huge files — they time out Groq

        for root, dirs, files in os.walk(project_path):
            if llm_call_count >= MAX_LLM_FILES:
                break
            dirs[:] = [d for d in dirs if d not in {"target", "build", ".git", ".gradle"}]
            for file in files:
                if llm_call_count >= MAX_LLM_FILES:
                    break
                if not self._is_java_source(file):
                    continue
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, project_path)
                try:
                    file_size = os.path.getsize(file_path)
                    if file_size > MAX_FILE_BYTES:
                        logger.info(f"[LLM Modernization] Skipping large file ({file_size}B): {rel_path}")
                        continue

                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        original = f.read()

                    # Skip framework-annotated files — LLM modernization can break them
                    if any(ann in original for ann in FRAMEWORK_ANNOTATIONS):
                        logger.info(f"[LLM Modernization] Skipping framework class: {rel_path}")
                        continue

                    prompt = f"""Modernize this Java {plan.source_version} code to Java {plan.target_version}.

Apply these Java {plan.target_version} features where appropriate: {features_str}.

Rules:
- Convert old if-else string/enum checks or old switch statements to switch expressions with arrow syntax ONLY when switching on String, enum, or int — NEVER on double/float/long primitives
- Replace multiline string concatenation with text blocks
- Replace manual instance checking and casting with pattern matching instanceof (e.g. if (x instanceof BigDecimal amount))
- Convert plain immutable DTOs with getters and constructor into Java records
- Replace Executors.newFixedThreadPool with Executors.newVirtualThreadPerTaskExecutor() where appropriate
- Replace HttpURLConnection with java.net.http.HttpClient
- Use var for local variables where the type is obvious
- Replace for-loops with streams where appropriate
- Replace new Date() with LocalDateTime.now() or Instant where appropriate, EXCEPT when passed as an argument to an entity/model setter expecting java.util.Date
- Keep ALL Spring/JPA annotations exactly as they are (@Service, @Repository, @Component, @Configuration etc.)
- Keep ALL method signatures exactly as they are
- Keep ALL existing logic and behavior identical
- Do NOT use primitive type patterns in switch (case double d && ...) — this is NOT valid Java 21 syntax
- Do NOT convert @Service/@Component/@Repository classes to records
- ADD any new imports required by the changes (e.g. java.time.LocalDateTime, java.util.stream.Collectors, java.util.Optional)
- REMOVE any imports that are no longer used after modernization
- Return ONLY the complete Java source code, nothing else

Original code:
{original}"""

                    modernized = invoke_llm(prompt, system_prompt=system_prompt, max_tokens=2048)
                    llm_call_count += 1
                    modernized = modernized.strip()
                    if modernized.startswith("```"):
                        lines = modernized.split("\n")
                        modernized = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

                    if modernized and modernized != original:
                        modernized = self._fix_llm_mistakes(modernized)
                        with open(file_path, "w", encoding="utf-8") as f:
                            f.write(modernized)

                        # Split into method-level change records
                        import re as _re
                        method_pattern = _re.compile(
                            r'((?:(?:public|private|protected|static|final|synchronized)\s+)+'
                            r'(?:[\w<>\[\],\s]+)\s+(\w+)\s*\([^)]*\)\s*(?:throws[^{]+)?\{)',
                            _re.MULTILINE
                        )
                        orig_methods = {m.group(2): self._extract_method(original, m) for m in method_pattern.finditer(original)}
                        mod_methods  = {m.group(2): self._extract_method(modernized, m) for m in method_pattern.finditer(modernized)}

                        recorded = False
                        for method_name, orig_body in orig_methods.items():
                            mod_body = mod_methods.get(method_name, "")
                            if orig_body and mod_body and orig_body.strip() != mod_body.strip():
                                impact = self._describe_modernization(orig_body, mod_body, method_name)
                                self.tracker.record(
                                    file_name=rel_path,
                                    change_type="CODE_MODERNIZATION",
                                    before_value=orig_body,
                                    after_value=mod_body,
                                    reason=f"LLM modernization: {features_str}",
                                    risk_level=RiskLevel.LOW,
                                    impact=impact,
                                    method_name=method_name,
                                )
                                recorded = True

                        # Fallback: record as single entry if no methods matched
                        if not recorded:
                            self.tracker.record(
                                file_name=rel_path,
                                change_type="CODE_MODERNIZATION",
                                before_value=original,
                                after_value=modernized,
                                reason=f"LLM modernization: {features_str}",
                                risk_level=RiskLevel.LOW,
                                impact=f"Modernized {os.path.basename(rel_path)} to Java {plan.target_version}",
                            )
                        modified += 1
                        logger.info(f"[LLM Modernization] Modernized {rel_path}")
                except Exception as e:
                    logger.warning(f"[LLM Modernization] Failed for {file_path}: {e}")
        return modified

    # ── Test Properties ───────────────────────────────────────────────────────

    def _ensure_test_properties(self, project_path: str):
        """Create src/test/resources/application.properties if missing.
        Prevents Spring Boot context failures when JPA is on the classpath
        but tests instantiate services manually.
        """
        test_resources = os.path.join(project_path, "src", "test", "resources")
        props_path = os.path.join(test_resources, "application.properties")
        if os.path.exists(props_path):
            return
        # Only create if there's a src/test directory (i.e. it's a Maven project)
        if not os.path.isdir(os.path.join(project_path, "src", "test")):
            return
        os.makedirs(test_resources, exist_ok=True)
        with open(props_path, "w", encoding="utf-8") as f:
            f.write(
                "spring.datasource.url=jdbc:h2:mem:testdb;DB_CLOSE_DELAY=-1\n"
                "spring.datasource.driver-class-name=org.h2.Driver\n"
                "spring.datasource.username=sa\n"
                "spring.datasource.password=\n"
                "spring.jpa.hibernate.ddl-auto=create-drop\n"
                "spring.jpa.database-platform=org.hibernate.dialect.H2Dialect\n"
            )
        self.tracker.record(
            file_name="src/test/resources/application.properties",
            change_type="BUILD_CONFIG",
            before_value="missing",
            after_value="H2 in-memory datasource for tests",
            reason="Spring Boot 3 requires datasource config when JPA is on classpath",
            risk_level=RiskLevel.LOW,
            impact="Added H2 in-memory datasource so Spring context loads in tests",
        )
        logger.info("[TransformationEngine] Created src/test/resources/application.properties")

    # ── Build Config ──────────────────────────────────────────────────────────

    def _update_build_config(self, project_path: str, plan: MigrationPlan) -> int:
        pom = os.path.join(project_path, "pom.xml")
        gradle = os.path.join(project_path, "build.gradle")
        gradle_kts = os.path.join(project_path, "build.gradle.kts")

        if os.path.exists(pom):
            return self._update_pom(pom, plan.source_version, plan.target_version)
        elif os.path.exists(gradle):
            return self._update_gradle(gradle, plan.source_version, plan.target_version)
        elif os.path.exists(gradle_kts):
            return self._update_gradle(gradle_kts, plan.source_version, plan.target_version)
        return 0

    def _update_pom(self, pom_path: str, source_ver: str, target_ver: str) -> int:
        with open(pom_path, "r", encoding="utf-8") as f:
            original = f.read()

        content = original

        # 1. Update properties
        for pattern, replacement in [
            (r"(<java\.version>)[^<]+(</java\.version>)", rf"\g<1>{target_ver}\2"),
            (r"(<maven\.compiler\.source>)[^<]+(</maven\.compiler\.source>)", rf"\g<1>{target_ver}\2"),
            (r"(<maven\.compiler\.target>)[^<]+(</maven\.compiler\.target>)", rf"\g<1>{target_ver}\2"),
            (r"(<maven\.compiler\.release>)[^<]+(</maven\.compiler\.release>)", rf"\g<1>{target_ver}\2"),
        ]:
            content = re.sub(pattern, replacement, content)

        # 2. Replace maven-compiler-plugin <configuration> block: use <release> instead of <source>/<target>
        content = re.sub(
            r"(<artifactId>maven-compiler-plugin</artifactId>.*?<configuration>).*?(</configuration>)",
            rf"\g<1>\n                    <release>{target_ver}</release>\n                \2",
            content, flags=re.DOTALL
        )
        # Update compiler plugin version
        content = re.sub(
            r"(<artifactId>maven-compiler-plugin</artifactId>\s*<version>)[^<]+(</version>)",
            r"\g<1>3.11.0\2", content
        )
        # Update surefire plugin version
        content = re.sub(
            r"(<artifactId>maven-surefire-plugin</artifactId>\s*<version>)[^<]+(</version>)",
            r"\g<1>3.1.0\2", content
        )

        # 3. Upgrade Spring Boot parent to 3.2.5 for Java 17+
        target_int = int(target_ver) if target_ver.isdigit() else 0
        if target_int >= 17:
            content = re.sub(
                r"(<artifactId>spring-boot-starter-parent</artifactId>\s*<version>)[^<]+(</version>)",
                r"\g<1>3.2.5\2", content
            )
            # Migrate MySQL connector from mysql:mysql-connector-java to com.mysql:mysql-connector-j
            content = re.sub(
                r"<groupId>mysql</groupId>\s*<artifactId>mysql-connector-java</artifactId>",
                "<groupId>com.mysql</groupId>\n\t\t\t<artifactId>mysql-connector-j</artifactId>",
                content
            )
            # Remove legacy jakarta.validation-api 2.x (which uses javax) if starter-validation is present
            content = re.sub(
                r"\s*<dependency>\s*<groupId>jakarta\.validation</groupId>\s*<artifactId>jakarta\.validation-api</artifactId>\s*<version>2\.[^<]+</version>\s*</dependency>",
                "",
                content,
                flags=re.DOTALL
            )

        # 4. Upgrade dependency versions
        for pattern, replacement in [
            (r"(<artifactId>lombok</artifactId>\s*<version>)[^<]+(</version>)", r"\g<1>1.18.30\2"),
            (r"(<artifactId>mockito-core</artifactId>\s*<version>)[^<]+(</version>)", r"\g<1>5.5.0\2"),
            (r"(<artifactId>jackson-databind</artifactId>\s*<version>)[^<]+(</version>)", r"\g<1>2.15.3\2"),
        ]:
            content = re.sub(pattern, replacement, content, flags=re.DOTALL)

        # 5. Replace old JAXB with jakarta JAXB (regex handles any indentation/version)
        content = re.sub(
            r"<groupId>javax\.xml\.bind</groupId>\s*<artifactId>jaxb-api</artifactId>\s*<version>[^<]+</version>",
            "<groupId>jakarta.xml.bind</groupId>\n            <artifactId>jakarta.xml.bind-api</artifactId>\n            <version>4.0.0</version>",
            content,
        )

        # 6. Remove JUnit 4 dependency (replaced by JUnit 5 via spring-boot-starter-test)
        content = re.sub(
            r"\s*<dependency>\s*<groupId>junit</groupId>\s*<artifactId>junit</artifactId>.*?</dependency>",
            "", content, flags=re.DOTALL
        )

        # 7. Remove junit-vintage-engine exclusion block (not needed with JUnit 5 only)
        content = re.sub(
            r"\s*<exclusions>\s*<exclusion>\s*<groupId>org\.junit\.vintage</groupId>.*?</exclusions>",
            "", content, flags=re.DOTALL
        )

        # 6. Inject compiler release if no property found
        if "<maven.compiler" not in content and "<java.version>" not in content:
            inject = f"\n        <maven.compiler.release>{target_ver}</maven.compiler.release>"
            content = re.sub(r"(<properties>)", rf"\1{inject}", content, count=1)

        if content != original:
            with open(pom_path, "w", encoding="utf-8") as f:
                f.write(content)
            self.tracker.record(
                file_name="pom.xml",
                change_type="BUILD_CONFIG",
                before_value=f"Java {source_ver}, Spring Boot 2.x, old dependencies",
                after_value=f"Java {target_ver}, Spring Boot 3.2.5, Lombok 1.18.30, Mockito 5.5.0, Jackson 2.15.3",
                reason=f"Full pom.xml upgrade for Java {target_ver} compatibility",
                risk_level=RiskLevel.MEDIUM,
                impact=f"pom.xml: Java {source_ver}→{target_ver}, Spring Boot 2.x→3.2.5, dependencies updated",
            )
            return 1
        return 0

    def _update_gradle(self, gradle_path: str, source_ver: str, target_ver: str) -> int:
        with open(gradle_path, "r", encoding="utf-8") as f:
            original = f.read()

        content = original
        for pattern, replacement in [
            (r"(sourceCompatibility\s*=\s*)['\"]?[\d.]+['\"]?", rf"\g<1>'{target_ver}'"),
            (r"(targetCompatibility\s*=\s*)['\"]?[\d.]+['\"]?", rf"\g<1>'{target_ver}'"),
            (r"(JavaVersion\.VERSION_)\d+", rf"\g<1>{target_ver}"),
        ]:
            content = re.sub(pattern, replacement, content)

        if content != original:
            with open(gradle_path, "w", encoding="utf-8") as f:
                f.write(content)
            self.tracker.record(
                file_name=os.path.basename(gradle_path),
                change_type="BUILD_CONFIG",
                before_value=f"Java version: {source_ver}",
                after_value=f"Java version: {target_ver}",
                reason=f"Upgrade sourceCompatibility/targetCompatibility to Java {target_ver}",
                risk_level=RiskLevel.LOW,
                impact=f"sourceCompatibility/targetCompatibility: {source_ver} → {target_ver}",
            )
            return 1
        return 0

    # ── OpenRewrite ───────────────────────────────────────────────────────────

    def _run_openrewrite(self, project_path: str, target_version: str) -> bool:
        recipe = OPENREWRITE_RECIPES.get(target_version)
        if not recipe:
            return False
        pom = os.path.join(project_path, "pom.xml")
        if not os.path.exists(pom):
            return False
        mvn = shutil.which("mvn")
        if not mvn:
            logger.warning("[OpenRewrite] Maven not found in PATH, skipping OpenRewrite")
            return False
        cmd = [mvn, "-f", pom, "org.openrewrite.maven:rewrite-maven-plugin:run",
               f"-Drewrite.activeRecipes={recipe}", "--no-transfer-progress", "-q"]
        try:
            result = subprocess.run(cmd, cwd=project_path, capture_output=True, text=True, timeout=60)
            if result.returncode == 0:
                self.tracker.record(
                    file_name="[OpenRewrite]", change_type="OPENREWRITE",
                    before_value="Pre-OpenRewrite state", after_value=f"Applied recipe: {recipe}",
                    reason=f"Automated AST-based migration to Java {target_version}",
                    risk_level=RiskLevel.MEDIUM, impact=f"OpenRewrite applied {recipe} — AST-level automated transforms",
                )
                return True
            logger.warning(f"[OpenRewrite] Recipe failed: {result.stderr[:300]}")
            return False
        except Exception as e:
            logger.error(f"[OpenRewrite] Error: {e}")
            return False

    # ── Rule-Based Source Transforms ──────────────────────────────────────────

    def _apply_source_rules(self, project_path: str, target_version: str) -> int:
        modified_files = 0
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if d not in {"target", "build", ".git", ".gradle"}]
            for file in files:
                if not self._is_java_source(file):
                    continue
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, project_path)
                if self._apply_rules_to_file(file_path, rel_path):
                    modified_files += 1
        return modified_files

    def _apply_rules_to_file(self, file_path: str, rel_path: str) -> bool:
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                original = f.read()
        except Exception:
            return False

        content = original
        lines = content.splitlines()
        for pattern, replacement, reason, risk in SOURCE_RULES:
            new_content = re.sub(pattern, replacement, content)
            if new_content != content:
                # Find the actual line before and after transformation
                line_num = 0
                before_line = ""
                for i, line in enumerate(lines, 1):
                    if re.search(pattern, line):
                        line_num = i
                        before_line = line.strip()
                        break
                after_line = re.sub(pattern, replacement, before_line).strip() if before_line else replacement
                self.tracker.record(
                    file_name=rel_path, change_type="API_REPLACEMENT",
                    before_value=before_line or pattern,
                    after_value=after_line,
                    reason=reason, risk_level=risk,
                    impact=f"{before_line} → {after_line}",
                    line_number=line_num,
                )
                content = new_content
                lines = content.splitlines()  # update lines for next rule's line search

        # Fix Base64.Encoder variable .encode() -> .encodeToString() calls
        # Find all variable names declared as java.util.Base64.Encoder and fix their .encode() calls
        encoder_vars = re.findall(r"java\.util\.Base64\.Encoder\s+(\w+)\s*=", content)
        for var in encoder_vars:
            fixed = re.sub(rf"\b{re.escape(var)}\.encode\(", f"{var}.encodeToString(", content)
            if fixed != content:
                self.tracker.record(
                    file_name=rel_path, change_type="API_REPLACEMENT",
                    before_value=f"{var}.encode(", after_value=f"{var}.encodeToString(",
                    reason="Base64.Encoder.encode() returns byte[], encodeToString() returns String",
                    risk_level=RiskLevel.HIGH,
                    impact=f"{var}.encode() → {var}.encodeToString() (returns String not byte[])",
                )
                content = fixed

        # Inject import java.util.Base64 if sun.misc was replaced and import is missing
        if "java.util.Base64" in content and "import java.util.Base64;" not in content:
            content = re.sub(
                r"(package\s+[\w.]+;\s*\n)",
                r"\1\nimport java.util.Base64;",
                content, count=1
            )

        if content != original:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            return True
        return False

    # ── Import Replacements ───────────────────────────────────────────────────

    def _apply_import_rules(self, project_path: str) -> int:
        modified_files = 0
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if d not in {"target", "build", ".git", ".gradle"}]
            for file in files:
                if not self._is_java_source(file):
                    continue
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, project_path)
                if self._apply_imports_to_file(file_path, rel_path):
                    modified_files += 1
        return modified_files

    def _apply_imports_to_file(self, file_path: str, rel_path: str) -> bool:
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                original = f.read()
        except Exception:
            return False

        content = original
        for old_import, new_import, reason in IMPORT_RULES:
            if old_import in content:
                # Find the actual full import line for a meaningful before/after
                before_line, after_line, line_num = "", "", 0
                for i, line in enumerate(content.splitlines(), 1):
                    if old_import in line:
                        before_line = line.strip()
                        after_line = line.replace(old_import, new_import).strip()
                        line_num = i
                        break
                content = content.replace(old_import, new_import)
                self.tracker.record(
                    file_name=rel_path, change_type="IMPORT_MIGRATION",
                    before_value=before_line or f"import {old_import}*;",
                    after_value=after_line or f"import {new_import}*;",
                    reason=reason, risk_level=RiskLevel.HIGH,
                    impact=f"{before_line} → {after_line}",
                    line_number=line_num,
                )

        if content != original:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            return True
        return False

    # ── Spring Security 6 Migration ───────────────────────────────────────────

    def _apply_spring_security_migration(self, project_path: str) -> int:
        modified = 0
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if d not in {"target", "build", ".git"}]
            for file in files:
                if not self._is_java_source(file):
                    continue
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, project_path)
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        original = f.read()
                    if "WebSecurityConfigurerAdapter" not in original:
                        continue

                    pkg_match = re.search(r"^(package\s+[\w.]+;)", original, re.MULTILINE)
                    package_line = pkg_match.group(1) if pkg_match else ""

                    cls_match = re.search(r"public class (\w+)", original)
                    class_name = cls_match.group(1) if cls_match else "SecurityConfig"

                    body_match = re.search(
                        r"protected void configure\(HttpSecurity http\) throws Exception \{(.+?)\n    \}",
                        original, re.DOTALL
                    )
                    if not body_match:
                        # fallback: grab everything between the method braces
                        body_match = re.search(
                            r"configure\(HttpSecurity http\)[^{]*\{(.+?)\}\s*(?:\}|$)",
                            original, re.DOTALL
                        )
                    http_body = body_match.group(1).strip() if body_match else ""

                    # Detect what was configured and build proper Spring Security 6 lambda DSL
                    has_csrf_disable = "csrf" in http_body and "disable" in http_body
                    has_permit_all = ".permitAll()" in http_body
                    permit_pattern = re.search(r'(?:antMatchers|requestMatchers)\("([^"]+)"\)', http_body)
                    permit_path = permit_pattern.group(1) if permit_pattern else "/api/**"
                    has_basic = "httpBasic" in http_body
                    has_form = "formLogin" in http_body

                    csrf_line = "\n            .csrf(csrf -> csrf.disable())" if has_csrf_disable else ""
                    auth_line = f'\n            .authorizeHttpRequests(auth -> auth\n                .requestMatchers("{permit_path}").permitAll()\n                .anyRequest().authenticated()\n            )' if has_permit_all else "\n            .authorizeHttpRequests(auth -> auth.anyRequest().authenticated())"
                    basic_line = "\n            .httpBasic(org.springframework.security.config.Customizer.withDefaults())" if has_basic else ""
                    form_line = "\n            .formLogin(org.springframework.security.config.Customizer.withDefaults())" if has_form else ""

                    modernized = f"""{package_line}

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.web.SecurityFilterChain;

@Configuration
@EnableWebSecurity
public class {class_name} {{

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {{
        http{csrf_line}{auth_line}{basic_line}{form_line};
        return http.build();
    }}
}}
"""
                    with open(file_path, "w", encoding="utf-8") as f:
                        f.write(modernized)
                    self.tracker.record(
                        file_name=rel_path, change_type="FRAMEWORK_UPDATE",
                        before_value="extends WebSecurityConfigurerAdapter",
                        after_value="@Bean SecurityFilterChain",
                        reason="WebSecurityConfigurerAdapter removed in Spring Security 6",
                        risk_level=RiskLevel.HIGH,
                        impact="Replaced extends WebSecurityConfigurerAdapter with @Bean SecurityFilterChain",
                    )
                    modified += 1
                except Exception as e:
                    logger.warning(f"Spring security migration failed for {file_path}: {e}")
        return modified

    # ── Observable/Observer Migration ─────────────────────────────────────────

    def _apply_observable_migration(self, project_path: str) -> int:
        modified = 0
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if d not in {"target", "build", ".git"}]
            for file in files:
                if not self._is_java_source(file):
                    continue
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, project_path)
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        original = f.read()
                    if "Observable" not in original and "Observer" not in original:
                        continue
                    content = original
                    # Remove extends Observable cleanly
                    content = re.sub(r"\s+extends\s+Observable", "", content)
                    # Remove Observable/Observer imports
                    content = re.sub(r"import java\.util\.Observable;\s*\n", "", content)
                    content = re.sub(r"import java\.util\.Observer;\s*\n", "", content)
                    # Remove setChanged() and notifyObservers(...) calls
                    content = re.sub(r"\s*setChanged\(\);\s*\n", "\n", content)
                    content = re.sub(r"\s*notifyObservers\([^)]*\);\s*\n", "\n", content)
                    if content != original:
                        with open(file_path, "w", encoding="utf-8") as f:
                            f.write(content)
                        self.tracker.record(
                            file_name=rel_path, change_type="API_REPLACEMENT",
                            before_value="extends Observable",
                            after_value="Observable removed (deprecated Java 9)",
                            reason="java.util.Observable deprecated in Java 9, removed calls",
                            risk_level=RiskLevel.MEDIUM,
                            impact="Removed extends Observable, setChanged(), notifyObservers() — deprecated since Java 9",
                        )
                        modified += 1
                except Exception as e:
                    logger.warning(f"Observable migration failed for {file_path}: {e}")
        return modified

    @staticmethod
    def _fix_llm_mistakes(source: str) -> str:
        """Fix common LLM-introduced type errors before writing to disk."""

        # 1. Revert invalid primitive type pattern matching in switch
        #    e.g. var tax = switch (taxableAmount) { case double d && d <= 100 -> ...; }
        #    This is NOT valid Java 21 — revert entire switch block to if-else
        def revert_primitive_switch(m):
            var_name = m.group(1)
            switch_var = m.group(2)
            body = m.group(3)
            cases = re.findall(r'case\s+\w+\s+(\w+)\s*&&\s*([^->]+)->\s*([^;]+);', body)
            default_match = re.search(r'default\s*->\s*([^;]+);', body)
            if not cases:
                return m.group(0)  # can't parse, leave as-is
            lines = [f'double {var_name};']
            for i, (var, cond, val) in enumerate(cases):
                cond_str = cond.strip().replace(var, switch_var)
                kw = 'if' if i == 0 else 'else if'
                lines.append(f'{kw} ({cond_str}) {var_name} = {val.strip()};')
            if default_match:
                lines.append(f'else {var_name} = {default_match.group(1).strip()};')
            return '\n        '.join(lines)

        source = re.sub(
            r'var\s+(\w+)\s*=\s*switch\s*\((\w+)\)\s*\{([^}]*case\s+\w+\s+\w+\s*&&[^}]*)\}\s*;',
            revert_primitive_switch,
            source,
            flags=re.DOTALL
        )

        # 2. Map.of() assigned to Map<String, Object> — type inference fails at compile time
        #    Replace: var x = Map.of(k,v,...); return x;  with HashMap
        source = re.sub(
            r'(Map<String,\s*Object>\s+\w+\s*=\s*)Map\.of\(',
            r'\1new java.util.HashMap<>() {{ ',
            source
        )
        source = re.sub(
            r'(var\s+\w+\s*=\s*)Map\.of\(([^;]+)\);(\s*return \w+;)',
            lambda m: _map_of_to_hashmap(m),
            source
        )

        # 3. Simpler Map.of() fix — just replace Map.of with new HashMap and put calls
        #    Pattern: var response = Map.of("k1", v1, "k2", v2, ...);
        def replace_map_of(m):
            var_name = re.search(r'var\s+(\w+)\s*=', m.group(0))
            name = var_name.group(1) if var_name else "map"
            pairs_str = m.group(1)
            # split on commas not inside parens
            pairs = re.split(r',\s*(?![^()]*\))', pairs_str)
            lines = [f'        Map<String, Object> {name} = new java.util.HashMap<>();']
            for i in range(0, len(pairs) - 1, 2):
                lines.append(f'        {name}.put({pairs[i].strip()}, {pairs[i+1].strip()});')
            return '\n'.join(lines)

        source = re.sub(
            r'var\s+\w+\s*=\s*Map\.of\(([^;]+)\);',
            replace_map_of,
            source
        )

        # 4. Fix LocalDateTime passed to Date setters (e.g. user.setCreatedAt(LocalDateTime.now()))
        source = re.sub(
            r'(\.setCreatedAt\()\s*LocalDateTime\.now\(\)\s*\)',
            r'\1new java.util.Date())',
            source
        )

        # 5. Fix sun.misc Base64 if left or modernized by LLM
        source = re.sub(r'new\s+sun\.misc\.BASE64Encoder\(\)', r'java.util.Base64.getEncoder()', source)
        source = re.sub(r'new\s+sun\.misc\.BASE64Decoder\(\)', r'java.util.Base64.getDecoder()', source)
        source = re.sub(r'sun\.misc\.BASE64Encoder', r'java.util.Base64.Encoder', source)
        source = re.sub(r'sun\.misc\.BASE64Decoder', r'java.util.Base64.Decoder', source)
        source = re.sub(r'return\s+(\w+)\.encode\(', r'return \1.encodeToString(', source)
        source = re.sub(r'(\w+)\.decodeBuffer\(', r'\1.decode(', source)

        return source

    @staticmethod
    def _describe_modernization(orig: str, mod: str, method_name: str) -> str:
        """Generate a short human-readable description of what changed in a method."""
        changes = []
        if "var " in mod and "var " not in orig:
            changes.append("introduced var for local variables")
        if "switch" in mod and ("switch" not in orig or "->" in mod and "->" not in orig):
            changes.append("converted if/else to switch expression")
        if '"""' in mod and '"""' not in orig:
            changes.append("replaced string concatenation with text block")
        if "LocalDateTime" in mod and "LocalDateTime" not in orig:
            changes.append("replaced new Date() with LocalDateTime")
        if ".stream()" in mod and ".stream()" not in orig:
            changes.append("replaced for-loop with stream")
        if "Optional" in mod and "Optional" not in orig:
            changes.append("replaced null return with Optional")
        if "instanceof" in mod and "instanceof" not in orig and "(" not in mod.split("instanceof")[1][:5]:
            changes.append("applied pattern matching instanceof")
        if "newVirtualThreadPerTaskExecutor" in mod and "newVirtualThreadPerTaskExecutor" not in orig:
            changes.append("adopted virtual threads executor")
        if "HttpClient" in mod and "HttpURLConnection" in orig:
            changes.append("migrated HttpURLConnection to HttpClient")
        if "teeing" in mod and "teeing" not in orig:
            changes.append("applied Collectors.teeing stream aggregation")
        if "Instant" in mod and "Calendar" in orig:
            changes.append("modernized Calendar/Date to java.time Instant")
        if changes:
            return f"{method_name}(): " + ", ".join(changes)
        # fallback: count changed lines
        orig_lines = set(orig.splitlines())
        mod_lines = set(mod.splitlines())
        diff_count = len(mod_lines - orig_lines)
        return f"{method_name}(): {diff_count} line(s) modernized to Java idioms"

    def _needs_jakarta_migration(self, plan: MigrationPlan) -> bool:
        target = int(plan.target_version) if plan.target_version.isdigit() else 0
        for step in plan.steps:
            if "jakarta" in str(step).lower() or "javax" in str(step).lower():
                return True
        return target >= 17
