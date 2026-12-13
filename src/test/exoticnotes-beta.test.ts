import { describe, expect, it } from 'vitest';
import { exoticnotesSource } from '@/lib/exoticnotes';
import { loadNewDocuments, NEW_DOCUMENT_CATEGORIES } from '@/lib/new-documents';
import { isPreviewProxyTarget } from '@/lib/test-document-proxy';
import { betaSiteOf } from '@/lib/beta-sites';

describe('Exotic Notes public catalog', () => {
  it('allows provider pages but never paid-file endpoints or impersonating hosts', () => {
    const item = { description: '', price: '', pdfUrl: 'https://exoticnotes.com/notes/primary/download/sample' };
    expect(exoticnotesSource(item)).toBe(item.pdfUrl);
    expect(betaSiteOf(item.pdfUrl).id).toBe('exoticnotes');
    for (const pdfUrl of ['https://exoticnotes.com/notes/primary/download/file/sample.pdf', 'https://exoticnotes.com.evil.example/notes/primary/download/sample', 'https://user:pass@exoticnotes.com/notes/primary/download/sample', 'http://exoticnotes.com/notes/primary/download/sample', 'https://exoticnotes.com:444/notes/primary/download/sample', 'https://exoticnotes.com/notes/primary/download/sample?file=secret', 'https://exoticnotes.com/primary']) {
      expect(exoticnotesSource({ ...item, pdfUrl })).toBeNull();
      expect(isPreviewProxyTarget(pdfUrl)).toBe(false);
    }
  });
  it('retains all 5,583 public document pages in lazy source-only categories', async () => {
    const categories = NEW_DOCUMENT_CATEGORIES.filter(entry => entry.key.startsWith('en-'));
    expect(categories).toHaveLength(12);
    expect(categories.reduce((sum, entry) => sum + entry.count, 0)).toBe(5583);
    const unique = new Set<string>();
    for (const category of categories) {
      const items = await loadNewDocuments(`exoticnotes--${category.key}`);
      expect(items?.length).toBe(category.count);
      for (const item of items ?? []) {
        expect(exoticnotesSource(item)).toBe(item.pdfUrl);
        expect(isPreviewProxyTarget(item.pdfUrl)).toBe(false);
        unique.add(item.pdfUrl);
      }
    }
    expect(unique.size).toBe(5583);
  });
});