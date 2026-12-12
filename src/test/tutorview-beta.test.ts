import { describe, expect, it } from 'vitest';
import { tutorviewSource } from '@/lib/tutorview';
import { loadNewDocuments, NEW_DOCUMENT_CATEGORIES } from '@/lib/new-documents';
import { isPreviewProxyTarget } from '@/lib/test-document-proxy';

describe('TutorView Beta access', () => {
  it('opens only legitimate provider document pages', () => {
    const item = { description: '', price: '', pdfUrl: 'https://tutorview.net/tv-pdf/notes?id=123' };
    expect(tutorviewSource(item)).toBe(item.pdfUrl);
    for (const pdfUrl of ['https://tutorview.net.evil.example/tv-pdf/notes?id=123', 'https://user:pass@tutorview.net/tv-pdf/notes?id=123', 'http://tutorview.net/tv-pdf/notes?id=123', 'https://tutorview.net/tv-pdf/notes', 'https://api.tutorview.net/api/v1/main/r2_file?file=secret.pdf']) {
      expect(tutorviewSource({ ...item, pdfUrl })).toBeNull();
      expect(isPreviewProxyTarget(pdfUrl)).toBe(false);
    }
  });
  it('retains the complete harvest and uses source pages even without file metadata', async () => {
    const categories = NEW_DOCUMENT_CATEGORIES.filter(entry => entry.key.startsWith('tv-'));
    expect(categories.reduce((sum, entry) => sum + entry.count, 0)).toBe(12540);
    let total = 0;
    for (const entry of categories) {
      const items = await loadNewDocuments(`tutorview--${entry.key}`);
      expect(items?.length).toBe(entry.count);
      expect(items?.every(item => tutorviewSource(item) && !isPreviewProxyTarget(item.pdfUrl))).toBe(true);
      total += items?.length ?? 0;
    }
    expect(total).toBe(12540);
  });
});