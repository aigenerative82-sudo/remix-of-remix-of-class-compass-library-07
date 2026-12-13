import type { ResourceRecord } from './resources';

/** Public page metadata never grants access to the provider's paid files. */
export function exoticnotesSource(item: ResourceRecord) {
  try {
    const url = new URL(item.pdfUrl);
    const parts = url.pathname.split('/').filter(Boolean);
    return url.protocol === 'https:' && url.hostname === 'exoticnotes.com' &&
      !url.username && !url.password && !url.port && !url.search && !url.hash &&
      ['notes', 'papers', 'schemes-of-work', 'books'].includes(parts[0] ?? '') &&
      parts.length >= 3 && parts[parts.length - 2] === 'download' && !parts.includes('file')
      ? url.href : null;
  } catch { return null; }
}