from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase


class FrontendTests(SimpleTestCase):
    def test_react_pages_load_but_missing_files_do_not(self):
        with TemporaryDirectory() as folder:
            Path(folder, "index.html").write_text("<title>LabReady</title>", encoding="utf-8")
            with self.settings(FRONTEND_DIST=Path(folder)):
                for url in ["/", "/labs/1", "/pc/abc"]:
                    self.assertContains(self.client.get(url), "LabReady")
                for url in ["/api/missing/", "/assets/missing.js", "/static/missing.css"]:
                    self.assertEqual(self.client.get(url).status_code, 404, url)

    def test_missing_build_is_a_404(self):
        with self.settings(FRONTEND_DIST=Path("does-not-exist")):
            self.assertEqual(self.client.get("/").status_code, 404)
