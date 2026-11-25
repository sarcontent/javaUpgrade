"""
Static Java migration knowledge documents.
These are chunked into the FAISS vector store for RAG retrieval.
"""

MIGRATION_DOCUMENTS = [
    # ── Java 8 → 11 ──────────────────────────────────────────────────────────
    {
        "id": "j8_11_removed_modules",
        "title": "Java 11: Removed EE and CORBA Modules",
        "content": (
            "Java 11 removed the following modules that were deprecated in Java 9: "
            "java.xml.bind (JAXB), java.xml.ws (JAX-WS), java.xml.ws.annotation, "
            "java.corba, java.transaction, java.se.ee, jdk.xml.bind, jdk.xml.ws. "
            "Fix: Add explicit Maven/Gradle dependencies. "
            "For JAXB add: jakarta.xml.bind:jakarta.xml.bind-api:4.0.0 and "
            "com.sun.xml.bind:jaxb-impl:4.0.3. "
            "For JAX-WS add: jakarta.xml.ws:jakarta.xml.ws-api:4.0.0."
        ),
    },
    {
        "id": "j8_11_httpclient",
        "title": "Java 11: New HttpClient API",
        "content": (
            "Java 11 introduced java.net.http.HttpClient as a standard replacement "
            "for the deprecated HttpURLConnection and Apache HttpClient for simple use cases. "
            "HttpClient supports HTTP/1.1 and HTTP/2, synchronous and asynchronous requests. "
            "Example: HttpClient.newHttpClient().send(request, BodyHandlers.ofString())."
        ),
    },
    {
        "id": "j8_11_string_methods",
        "title": "Java 11: New String Methods",
        "content": (
            "Java 11 added: isBlank(), lines(), strip(), stripLeading(), stripTrailing(), repeat(n). "
            "strip() is Unicode-aware unlike trim(). "
            "lines() returns a Stream<String> splitting on line terminators."
        ),
    },
    {
        "id": "j8_11_var",
        "title": "Java 10/11: Local Variable Type Inference (var)",
        "content": (
            "Java 10 introduced 'var' for local variable type inference. "
            "var list = new ArrayList<String>(); is equivalent to ArrayList<String> list = new ArrayList<>(); "
            "Java 11 allows var in lambda parameters: (var x, var y) -> x + y. "
            "var cannot be used for fields, method parameters, or return types."
        ),
    },
    # ── Java 11 → 17 ─────────────────────────────────────────────────────────
    {
        "id": "j11_17_records",
        "title": "Java 16: Records",
        "content": (
            "Records are immutable data classes. "
            "record Point(int x, int y) {} automatically generates constructor, "
            "getters (x(), y()), equals(), hashCode(), toString(). "
            "Records can implement interfaces but cannot extend classes. "
            "Replace simple POJOs/DTOs with records to reduce boilerplate."
        ),
    },
    {
        "id": "j11_17_sealed",
        "title": "Java 17: Sealed Classes",
        "content": (
            "Sealed classes restrict which classes can extend or implement them. "
            "sealed interface Shape permits Circle, Rectangle, Triangle {} "
            "Permitted subclasses must be in the same package or module. "
            "Subclasses must be final, sealed, or non-sealed."
        ),
    },
    {
        "id": "j11_17_pattern_matching",
        "title": "Java 16: Pattern Matching for instanceof",
        "content": (
            "Pattern matching eliminates explicit casting after instanceof. "
            "Old: if (obj instanceof String) { String s = (String) obj; } "
            "New: if (obj instanceof String s) { s.length(); } "
            "The pattern variable s is scoped to the if block."
        ),
    },
    {
        "id": "j11_17_text_blocks",
        "title": "Java 15: Text Blocks",
        "content": (
            "Text blocks are multi-line string literals using triple quotes. "
            'String json = """ { "name": "value" } """; '
            "Indentation is automatically stripped based on the closing delimiter position. "
            "Replaces string concatenation for SQL, JSON, HTML, XML."
        ),
    },
    {
        "id": "j11_17_security_manager",
        "title": "Java 17: SecurityManager Deprecated",
        "content": (
            "SecurityManager was deprecated for removal in Java 17 and removed in Java 18. "
            "Remove all System.setSecurityManager() calls. "
            "Remove SecurityManager subclasses. "
            "Use modern security mechanisms: module system, OS-level sandboxing."
        ),
    },
    # ── Java 17 → 21 ─────────────────────────────────────────────────────────
    {
        "id": "j17_21_virtual_threads",
        "title": "Java 21: Virtual Threads (Project Loom)",
        "content": (
            "Virtual threads are lightweight threads managed by the JVM. "
            "Create with: Thread.ofVirtual().start(runnable) or "
            "Executors.newVirtualThreadPerTaskExecutor(). "
            "Replace thread pools for I/O-bound workloads. "
            "Spring Boot 3.2+ enables virtual threads with spring.threads.virtual.enabled=true. "
            "Do not use thread pools with virtual threads - create one per task."
        ),
    },
    {
        "id": "j17_21_sequenced_collections",
        "title": "Java 21: Sequenced Collections",
        "content": (
            "Java 21 added SequencedCollection, SequencedSet, SequencedMap interfaces. "
            "New methods: getFirst(), getLast(), addFirst(), addLast(), reversed(). "
            "List, Deque, SortedSet, LinkedHashSet, LinkedHashMap implement these. "
            "Replace list.get(0) with list.getFirst() and list.get(list.size()-1) with list.getLast()."
        ),
    },
    {
        "id": "j17_21_pattern_switch",
        "title": "Java 21: Pattern Matching for Switch",
        "content": (
            "Switch expressions support pattern matching and guarded patterns. "
            "switch (obj) { case Integer i when i > 0 -> positive; case String s -> s.length(); } "
            "Null cases are now supported: case null -> handleNull(); "
            "Replaces chains of if-else instanceof checks."
        ),
    },
    {
        "id": "j17_21_record_patterns",
        "title": "Java 21: Record Patterns",
        "content": (
            "Record patterns allow destructuring in instanceof and switch. "
            "if (obj instanceof Point(int x, int y)) { use x and y directly; } "
            "Nested record patterns are supported."
        ),
    },
    # ── Spring Boot Migrations ────────────────────────────────────────────────
    {
        "id": "sb2_sb3_jakarta",
        "title": "Spring Boot 3: javax to jakarta namespace migration",
        "content": (
            "Spring Boot 3 requires Jakarta EE 10. All javax.* imports must change to jakarta.*. "
            "javax.servlet -> jakarta.servlet, "
            "javax.persistence -> jakarta.persistence, "
            "javax.validation -> jakarta.validation, "
            "javax.annotation -> jakarta.annotation, "
            "javax.transaction -> jakarta.transaction. "
            "OpenRewrite recipe: org.openrewrite.java.migrate.jakarta.JavaxMigrationToJakarta."
        ),
    },
    {
        "id": "sb2_sb3_actuator",
        "title": "Spring Boot 3: Actuator and Security Changes",
        "content": (
            "Spring Boot 3 requires Spring Security 6. "
            "WebSecurityConfigurerAdapter was removed - use SecurityFilterChain bean instead. "
            "antMatchers() replaced by requestMatchers(). "
            "authorizeRequests() replaced by authorizeHttpRequests(). "
            "Spring Boot 3 minimum Java version is 17."
        ),
    },
    {
        "id": "sb1_sb2_migration",
        "title": "Spring Boot 1.x to 2.x Migration",
        "content": (
            "Spring Boot 2 requires Java 8 minimum. "
            "spring-boot-starter-security auto-configures security differently. "
            "Actuator endpoints moved under /actuator prefix. "
            "spring.datasource.* properties changed. "
            "Thymeleaf 3 is default - update templates."
        ),
    },
    # ── Dependency Upgrades ───────────────────────────────────────────────────
    {
        "id": "dep_lombok",
        "title": "Lombok Compatibility with Java 17/21",
        "content": (
            "Lombok 1.18.24+ supports Java 17. Lombok 1.18.30+ supports Java 21. "
            "Add JVM arg for Java 16+: --add-opens java.base/java.lang=ALL-UNNAMED. "
            "In Maven surefire plugin add: <arg>--add-opens=java.base/java.lang=ALL-UNNAMED</arg>."
        ),
    },
    {
        "id": "dep_mockito",
        "title": "Mockito Compatibility",
        "content": (
            "Mockito 4.x supports Java 17. Mockito 5.x supports Java 21. "
            "Mockito 5 dropped support for Java 8. "
            "Update: org.mockito:mockito-core from 3.x to 5.x for Java 21 projects."
        ),
    },
    {
        "id": "dep_junit5",
        "title": "JUnit 5 Migration from JUnit 4",
        "content": (
            "JUnit 5 (Jupiter) replaces JUnit 4. "
            "org.junit.Test -> org.junit.jupiter.api.Test. "
            "org.junit.Assert -> org.junit.jupiter.api.Assertions. "
            "@RunWith(SpringRunner.class) -> @ExtendWith(SpringExtension.class). "
            "@Before -> @BeforeEach, @After -> @AfterEach. "
            "Add: org.junit.jupiter:junit-jupiter:5.10.0."
        ),
    },
    {
        "id": "dep_jackson",
        "title": "Jackson Compatibility",
        "content": (
            "Jackson 2.15+ supports Java 21. "
            "Jackson 2.12+ supports Java records natively. "
            "For Spring Boot 3: use jackson-databind 2.15.x. "
            "Remove jackson-databind-nullable if causing conflicts."
        ),
    },
    # ── Build Tool Updates ────────────────────────────────────────────────────
    {
        "id": "maven_java21",
        "title": "Maven Configuration for Java 21",
        "content": (
            "Set maven.compiler.source and maven.compiler.target to 21 in pom.xml properties. "
            "Or use maven.compiler.release=21 (preferred, sets source+target+bootclasspath). "
            "maven-compiler-plugin 3.11.0+ required for Java 21. "
            "maven-surefire-plugin 3.1.0+ required for Java 21 tests. "
            "Add to properties: <maven.compiler.release>21</maven.compiler.release>."
        ),
    },
    {
        "id": "gradle_java21",
        "title": "Gradle Configuration for Java 21",
        "content": (
            "Set sourceCompatibility = JavaVersion.VERSION_21 in build.gradle. "
            "Or use java { toolchain { languageVersion = JavaLanguageVersion.of(21) } }. "
            "Gradle 8.4+ has full Java 21 support. "
            "Update gradle wrapper: ./gradlew wrapper --gradle-version=8.5."
        ),
    },
    # ── Common Deprecated APIs ────────────────────────────────────────────────
    {
        "id": "deprecated_date",
        "title": "Replace java.util.Date and Calendar",
        "content": (
            "java.util.Date and Calendar are deprecated. "
            "Replace Date with java.time.Instant or java.time.LocalDateTime. "
            "Replace Calendar with java.time.ZonedDateTime. "
            "Replace SimpleDateFormat with java.time.format.DateTimeFormatter. "
            "new Date() -> Instant.now(). "
            "new Date(long) -> Instant.ofEpochMilli(long)."
        ),
    },
    {
        "id": "deprecated_base64",
        "title": "Replace sun.misc.BASE64Encoder/Decoder",
        "content": (
            "sun.misc.BASE64Encoder and BASE64Decoder are internal APIs removed in Java 11. "
            "Replace with java.util.Base64 (available since Java 8). "
            "new BASE64Encoder().encode(bytes) -> Base64.getEncoder().encodeToString(bytes). "
            "new BASE64Decoder().decodeBuffer(str) -> Base64.getDecoder().decode(str)."
        ),
    },
    {
        "id": "deprecated_boxing",
        "title": "Replace Deprecated Constructor Boxing",
        "content": (
            "new Integer(x), new Long(x), new Double(x), new Boolean(x) are deprecated since Java 9 "
            "and removed in Java 17+. "
            "Replace with: Integer.valueOf(x), Long.valueOf(x), Double.valueOf(x), Boolean.valueOf(x). "
            "Or use autoboxing: int -> Integer assignment directly."
        ),
    },
    {
        "id": "openrewrite_recipes",
        "title": "OpenRewrite Recipes for Java Migration",
        "content": (
            "Key OpenRewrite recipes for Java migration: "
            "org.openrewrite.java.migrate.UpgradeToJava21 - comprehensive Java 21 upgrade. "
            "org.openrewrite.java.migrate.UpgradeToJava17 - Java 17 upgrade. "
            "org.openrewrite.java.migrate.UpgradeToJava11 - Java 11 upgrade. "
            "org.openrewrite.java.migrate.jakarta.JavaxMigrationToJakarta - javax to jakarta. "
            "org.openrewrite.java.spring.boot3.UpgradeSpringBoot_3_2 - Spring Boot 3.2 upgrade. "
            "Run via: mvn rewrite:run -Drewrite.activeRecipes=<recipe>."
        ),
    },
    {
        "id": "module_system",
        "title": "Java 9+ Module System (JPMS)",
        "content": (
            "Java 9 introduced the module system (JPMS). "
            "Unnamed module: classpath code without module-info.java - works as before. "
            "Strong encapsulation: internal JDK APIs (sun.*, com.sun.*) are inaccessible by default. "
            "Fix: add --add-opens or --add-exports JVM flags, or replace with public APIs. "
            "Common flag: --add-opens java.base/java.lang=ALL-UNNAMED."
        ),
    },
]
