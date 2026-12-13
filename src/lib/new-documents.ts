import type { ResourceRecord } from './resources';
import categories from '@/data/new-documents/index.json';
import { isVisibleDocument } from './document-formats';
import { isLibraryDownloadLink } from './test-document-proxy';
import { youtubeLesson } from './youtube-links';
import { betaSiteOf, findBetaSite } from './beta-sites';
import { tutorviewSource } from './tutorview';
import { exoticnotesSource } from './exoticnotes';

// Beta collection kept apart from the main catalog so it can be tested before integration.
export type NewDocumentsCategory = { key: string; label: string; count: number };
export const NEW_DOCUMENT_CATEGORIES: NewDocumentsCategory[] = categories;
const files = import.meta.glob<{ default: ResourceRecord[] }>(['../data/new-documents/*.json', '!../data/new-documents/index.json']);

// A key is either a whole category ("p1-notes") or one site's share of it ("asbat--p1-notes").
function splitKey(key: string) {
  const [first, second] = key.split('--');
  const site = second === undefined ? undefined : findBetaSite(first ?? '');
  return { site, category: second === undefined ? key : second, valid: second === undefined || !!site };
}

export function findNewDocumentsCategory(key: string): NewDocumentsCategory | undefined {
  const parts = splitKey(key);
  const category = parts.valid ? NEW_DOCUMENT_CATEGORIES.find(entry => entry.key === parts.category) : undefined;
  if (!category || !parts.site) return category;
  return { ...category, key, label: `${category.label} — ${parts.site.label}` };
}

export async function loadNewDocuments(key: string) {
  const { site, category, valid } = splitKey(key);
  const load = valid ? files[`../data/new-documents/${category}.json`] : undefined;
  if (!load) return null;
  const visible = (await load()).default.filter(item => exoticnotesSource(item) || tutorviewSource(item) || isVisibleDocument(item) || isLibraryDownloadLink(item.pdfUrl) || youtubeLesson(item.pdfUrl));
  return site ? visible.filter(item => betaSiteOf(item.pdfUrl).id === site.id) : visible;
}
