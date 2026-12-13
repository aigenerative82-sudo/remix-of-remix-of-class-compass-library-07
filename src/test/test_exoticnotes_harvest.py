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

    def export_urls(self, urls):
        xml = '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(
            f'<url><loc>{url}</loc></url>' for url in urls) + '</urlset>'
        return harvest.export(xml, include_file_urls=True)

    def test_authorized_export_copies_exact_file_url(self):
        page = 'https://exoticnotes.com/notes/primary/download/p1-maths'
        file = page.replace('/download/', '/download/file/') + '.pdf'
        snapshot, report = self.export_urls([page, file, file])
        item = snapshot['classes']['primary']['sections']['Lesson Notes'][0]
        self.assertEqual(item['pdfUrl'], file)
        self.assertEqual(item['format'], 'pdf')
        self.assertEqual(item['sourcePage'], page)
        self.assertIsNone(item['price'])
        self.assertEqual(report['fileUrlsIncluded'], 1)

    def test_page_already_has_file_extension(self):
        page = 'https://exoticnotes.com/papers/primary/download/examination.doc'
        file = page.replace('/download/', '/download/file/')
        snapshot, report = self.export_urls([page, file])
        item = snapshot['classes']['primary']['sections']['Past Papers'][0]
        self.assertEqual(item['pdfUrl'], file)
        self.assertEqual(item['format'], 'doc')
        self.assertEqual(report['missingFileMatches'], [])

    def test_missing_and_ambiguous_links_are_not_invented(self):
        page = 'https://exoticnotes.com/books/download/book'
        prefix = page.replace('/download/', '/download/file/')
        for files in [[], [prefix + '.pdf', prefix + '.docx']]:
            snapshot, report = self.export_urls([page, *files])
            item = snapshot['classes']['books']['sections']['Other Documents'][0]
            self.assertIsNone(item['pdfUrl'])
            self.assertEqual(report['fileUrlsIncluded'], 0)
            self.assertEqual(report['ambiguousFileMatches'] if files else report['missingFileMatches'], [page])

    def test_file_url_validation(self):
        for url in ['https://exoticnotes.com.evil.example/books/download/file/a.pdf',
                    'http://exoticnotes.com/books/download/file/a.pdf',
                    'https://exoticnotes.com/books/download/file/a.pdf?token=x',
                    'https://exoticnotes.com/books/download/file/a.exe']:
            self.assertIsNone(harvest.file_page(url))


if __name__ == '__main__':
    unittest.main()