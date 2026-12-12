import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("health", Path(__file__).resolve().parents[2] / "scripts/check-documents-health.py")
health = importlib.util.module_from_spec(spec)
spec.loader.exec_module(health)


class DocumentHealthTest(unittest.TestCase):
    entry = {"url": "https://sharebility.net/example.pdf", "title": "Example", "category": "s4", "host": "sharebility.net"}

    def response(self, status, content="application/pdf"):
        return {"httpStatus": status, "contentType": content, "finalUrl": self.entry["url"], "error": "", "body": ""}

    def test_repeated_404_is_missing(self):
        result = health.check(self.entry, lambda *_: self.response(404), lambda _: None)
        self.assertEqual(result["status"], "confirmed_missing")
        self.assertEqual(result["observations"], [404, 404])

    def test_repeated_410_is_missing(self):
        self.assertEqual(health.check(self.entry, lambda *_: self.response(410), lambda _: None)["status"], "confirmed_missing")

    def test_temporary_errors_are_not_missing(self):
        for status in [0, 429, 500, 520]:
            with self.subTest(status=status):
                self.assertEqual(health.check(self.entry, lambda *_: self.response(status), lambda _: None)["status"], "review")

    def test_restricted_access_is_not_deletion(self):
        for status in [401, 403]:
            self.assertEqual(health.check(self.entry, lambda *_: self.response(status), lambda _: None)["status"], "review")

    def test_html_200_is_not_a_working_document(self):
        self.assertEqual(health.check(self.entry, lambda *_: self.response(200, "text/html"), lambda _: None)["status"], "review")

    def test_head_failure_falls_back_to_get(self):
        result = health.check(self.entry, lambda _, method: self.response(405 if method == "HEAD" else 206), lambda _: None)
        self.assertEqual(result["status"], "available")

    def test_recovery_cancels_missing_classification(self):
        replies = iter([404, 404, 200])
        result = health.check(self.entry, lambda *_: self.response(next(replies)), lambda _: None)
        self.assertEqual(result["status"], "available")

    def test_category_metadata_is_not_a_document(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "index.json").write_text('[{"key":"s4","count":1}]')
            (path / "s4.json").write_text('[{"title":"Example","pdfUrl":"https://example.org/file.pdf"}]')
            self.assertEqual(len(health.entries(path)), 1)

    def test_report_keeps_unchecked_separate_and_never_edits_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            health.write_reports(path, [self.entry], {})
            import json
            summary = json.loads((path / "summary.json").read_text())
            self.assertEqual(summary["counts"], {"not_checked": 1})
            self.assertFalse(summary["catalogModified"])


if __name__ == "__main__":
    unittest.main()