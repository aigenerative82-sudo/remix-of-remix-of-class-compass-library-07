import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('exotic_harvest', Path(__file__).resolve().parents[2] / 'scripts/harvest-exoticnotes.py')
harvest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harvest)


class ExoticHarvestTest(unittest.TestCase):
    def test_public_pages_only_and_deduplication(self):
        page = 'https://exoticnotes.com/notes/primary/download/p1-maths'
        xml = '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(
            f'<url><loc>{url}</loc></url>' for url in [page, page, page.replace('/download/', '/download/file/') + '.pdf', 'https://exoticnotes.com/primary']) + '</urlset>'
        snapshot, report = harvest.export(xml)
        self.assertEqual(report['uniqueDocumentPages'], 1)
        group = snapshot['classes']['primary']
        self.assertEqual(group['found'], 1)
        item = group['sections']['Lesson Notes'][0]
        self.assertEqual(item['sourcePage'], page)
        self.assertEqual(item['title'], 'p1 maths')
        self.assertIsNone(item['pdfUrl'])
        self.assertIsNone(item['price'])

    def test_rejects_non_provider_and_file_urls(self):
        for url in ['https://exoticnotes.com.evil.example/books/download/a', 'http://exoticnotes.com/books/download/a', 'https://exoticnotes.com/books/download/file/a.pdf', 'https://exoticnotes.com/books/download/a?token=x']:
            self.assertFalse(harvest.source_page(url))


if __name__ == '__main__':
    unittest.main()