# Dependency resolution design

Evidence sources: generated Java imports, source Maven POMs, source JAR binaries,
and Maven compiler diagnostics. Recognised dependencies use curated Maven
coordinates. Unknown JARs are retained in a project-local file repository with
review-required placeholder coordinates. Legacy Struts/Java EE servlet/JSP APIs
are excluded from automatic carry-over to Spring Boot 3.

The catalogue is finite. JAR filenames may be misleading; transitive dependencies,
licensing, security status and Java 17 compatibility require review. Build success
does not establish business-behaviour equivalence.
