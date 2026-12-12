import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("harvest", Path(__file__).resolve().parents[2] / "scripts/harvest-tutorview.py")
harvest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harvest)


class TutorViewHarvestTest(unittest.TestCase):
    def test_requested_sections(self):
        cases = {"BABY LESSON NOTES": "Lesson Notes", "P6 END OF TERM EXAMINATION": "Past Papers",
                 "BABY SCHEMES all terms": "Schemes Of Work", "P7 HOLIDAY PACKAGE": "Holiday Packages",
                 "Geometry": "Other Documents"}
        for title, expected in cases.items():
            self.assertEqual(harvest.section(title), expected)

    def test_no_thumbnail_or_protected_link_derivation(self):
        self.assertEqual(harvest.safe_link("https://api.tutorview.net/api/v1/main/protected-media/r2_file?file=a.pdf"), "")
        self.assertEqual(harvest.safe_link("https://other.example/a.pdf"), "")
        self.assertEqual(harvest.safe_link(""), "")

    def test_export_fields(self):
        item = {"ID": 4, "number": "test-id", "name": "Lesson  Notes", "subject_number": "science"}
        result = harvest.record(item, {"file_name": "notes.pdf", "pdf_url": "https://api.tutorview.net/api/v1/main/r2_file?file=notes.pdf&cat=pdf&file-details=Lesson Notes.pdf"})
        self.assertEqual(set(result), {"title", "description", "price", "pdfUrl", "format", "sourcePage", "tutorviewId"})
        self.assertEqual(result["format"], "pdf")
        self.assertEqual(result["tutorviewId"], 4)
        self.assertIsNone(result["price"])
        self.assertIn("Lesson+Notes.pdf", result["pdfUrl"])

    def test_native_classes_not_fabricated(self):
        self.assertEqual(harvest.class_key("Baby Class", "Nursery"), "baby")
        self.assertEqual(harvest.class_key("Primary Seven", "Primary"), "p7")
        self.assertEqual(harvest.class_key("Ordinary level", "Secondary"), "secondary-ordinary-level")


if __name__ == "__main__":
    unittest.main()