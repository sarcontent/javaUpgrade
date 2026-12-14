import unittest
import sys
import types
sys.modules.setdefault("openai", types.SimpleNamespace(OpenAI=object))
from app.migration_service import _jsp_target_path
from app.scaffold_templates import scaffold_files

class ThymeleafMigrationTests(unittest.TestCase):
    def test_jsp_maps_to_template_html(self):
        self.assertEqual(_jsp_target_path("src/main/webapp/WEB-INF/jsp/request.jsp"),
                         "src/main/resources/templates/jsp/request.html")

    def test_root_jsp_maps_to_template_html(self):
        self.assertEqual(_jsp_target_path("WebContent/index.jsp"),
                         "src/main/resources/templates/index.html")

    def test_scaffold_has_thymeleaf_and_jar_plugin(self):
        files = scaffold_files()
        self.assertIn("spring-boot-starter-thymeleaf", files["pom.xml"])
        self.assertIn("spring.thymeleaf.prefix=classpath:/templates/", files["src/main/resources/application.properties"])
        self.assertIn("spring-boot-maven-plugin", files["pom.xml"])

if __name__ == "__main__":
    unittest.main()
