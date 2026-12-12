import type { ResourceRecord } from './resources';

/** TutorView metadata is not download permission. Only link to the provider page. */
export function tutorviewSource(item: ResourceRecord) {
  try {
    const url = new URL(item.pdfUrl);
    return url.protocol === 'https:' && url.hostname === 'tutorview.net' &&
      !url.username && !url.password && !url.port && url.pathname.startsWith('/tv-pdf/') &&
      !!url.searchParams.get('id') ? url.href : null;
  } catch { return null; }
}