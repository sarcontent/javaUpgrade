import tempfile
import unittest
from pathlib import Path
from app.package_reference_resolver import resolve_package_references

class PackageReferenceResolverTests(unittest.TestCase):
    def test_rewrites_stale_imports_to_actual_generated_packages(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            controller = root / 'src/main/java/com/migrated/controller/ListRequestController.java'
            model = root / 'src/main/java/com/migrated/model/Request.java'
            dao = root / 'src/main/java/com/migrated/repository/RequestRepository.java'
            for p in (controller, model, dao): p.parent.mkdir(parents=True, exist_ok=True)
            model.write_text('package com.migrated.model;\npublic class Request {}', encoding='utf-8')
            dao.write_text('package com.migrated.repository;\npublic interface RequestRepository {}', encoding='utf-8')
            controller.write_text('package com.migrated.controller;\nimport com.empresa.struts.dao.RequestRepository;\nimport com.empresa.struts.models.Request;\npublic class ListRequestController {}', encoding='utf-8')
            result = resolve_package_references(root)
            updated = controller.read_text(encoding='utf-8')
            self.assertIn('import com.migrated.repository.RequestRepository;', updated)
            self.assertIn('import com.migrated.model.Request;', updated)
            self.assertEqual(result['status'], 'updated')
            self.assertEqual(result['unresolved_references'], [])

    def test_reports_missing_generated_class(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            controller = root / 'src/main/java/com/migrated/controller/C.java'
            controller.parent.mkdir(parents=True)
            controller.write_text('package com.migrated.controller;\nimport com.empresa.struts.dao.MissingDao;\npublic class C {}', encoding='utf-8')
            result = resolve_package_references(root)
            self.assertTrue(result['unresolved_references'])
            self.assertIn('not generated', result['unresolved_references'][0]['reason'])

if __name__ == '__main__': unittest.main()
