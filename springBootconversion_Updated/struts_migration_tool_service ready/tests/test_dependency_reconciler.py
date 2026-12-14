import tempfile, unittest
from pathlib import Path
from app.dependency_reconciler import reconcile_dependencies
POM = """<project xmlns="http://maven.apache.org/POM/4.0.0"><modelVersion>4.0.0</modelVersion><dependencies><dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency></dependencies></project>"""
class Tests(unittest.TestCase):
 def project(self,tmp):
  p=Path(tmp); (p/"src/main/java/com/migrated").mkdir(parents=True); (p/"pom.xml").write_text(POM); return p
 def test_import_mapping(self):
  with tempfile.TemporaryDirectory() as t:
   p=self.project(t); (p/"src/main/java/com/migrated/A.java").write_text("import com.google.gson.Gson;")
   r=reconcile_dependencies(p); self.assertIn("com.google.code.gson:gson:2.13.2",r["added_dependencies"])
 def test_idempotent(self):
  with tempfile.TemporaryDirectory() as t:
   p=self.project(t); (p/"src/main/java/com/migrated/A.java").write_text("import org.jsoup.Jsoup;")
   self.assertEqual(len(reconcile_dependencies(p)["added_dependencies"]),1)
   self.assertEqual(reconcile_dependencies(p)["added_dependencies"],[])
 def test_source_pom(self):
  with tempfile.TemporaryDirectory() as t:
   p=self.project(t); src=p/"source"; src.mkdir()
   (src/"pom.xml").write_text("<project><dependencies><dependency><groupId>com.acme</groupId><artifactId>business-sdk</artifactId><version>2.4.1</version></dependency></dependencies></project>")
   r=reconcile_dependencies(p,source_root=src); self.assertIn("com.acme:business-sdk:2.4.1",r["added_dependencies"])
 def test_unknown_jar_preserved(self):
  with tempfile.TemporaryDirectory() as t:
   p=self.project(t); src=p/"source/WEB-INF/lib"; src.mkdir(parents=True); (src/"AcmeSDK-7.2.jar").write_bytes(b"test-jar")
   r=reconcile_dependencies(p,source_root=p/"source")
   self.assertEqual(r["local_jars_require_review"],1)
   self.assertTrue(list((p/"lib-repo").rglob("*.jar")))
   self.assertIn("<id>project-local-legacy-libs</id>",(p/"pom.xml").read_text())
if __name__=="__main__": unittest.main()
