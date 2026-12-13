import { useMemo } from 'react';
import { getRouteApi } from '@tanstack/react-router';
import { DocumentSearchInput } from './document-search-input';
import { Button } from './ui/button';
import { searchDocuments } from '@/lib/document-search';
import { resourceTitle, type ResourceRecord } from '@/lib/resources';
import { tutorviewSource } from '@/lib/tutorview';
import { exoticnotesSource } from '@/lib/exoticnotes';
import '@/styles/document-gallery.css';

const route = getRouteApi('/new-documents/$category');

export function TutorviewDocuments({ title, items, provider = 'TutorView' }: { title: string; items: ResourceRecord[]; provider?: 'TutorView' | 'Exotic Notes' }) {
  const source = provider === 'Exotic Notes' ? exoticnotesSource : tutorviewSource;
  const search = route.useSearch();
  const navigate = route.useNavigate();
  const query = search.q ?? '';
  const limit = Math.max(42, Math.min(items.length || 42, search.limit ?? 42));
  const matches = useMemo(() => searchDocuments(items, query), [items, query]);
  return <section className="dg mt-5">
    <h1 className="text-2xl">{title.replace(/ \| Fresh Teacher$/, '')}</h1>
    <p>{provider} catalog metadata for Beta testing. Open documents on {provider}, where sign-in, payment or permission may be required. File availability has not been verified.</p>
    {provider === 'Exotic Notes' && <p>Titles come from public page addresses. Categories follow the source site; exact classes, prices and formats have not been verified.</p>}
    <DocumentSearchInput query={query} onChange={value => { void navigate({ search: previous => {
      const { q: _query, limit: _limit, ...rest } = previous;
      return { ...rest, ...(value ? { q: value } : {}) };
    }, replace: true }); }} />
    <p role="status">{matches.length.toLocaleString()} documents</p>
    <div className="dg-cards dg-grid">
      {matches.slice(0, limit).map((item, index) => <article className="dg-card" key={`${item.pdfUrl}-${index}`}>
        <div className="dg-card-body">
          <h2 className="dg-card-title">{resourceTitle(item)}</h2><p>{item.description}</p>
          {source(item) && <Button asChild variant="source" size="source"><a href={source(item) ?? ''} target="_blank" rel="noopener noreferrer">Open on {provider}</a></Button>}
        </div>
      </article>)}
    </div>
    {matches.length > limit && <Button variant="source" size="source" onClick={() => { void navigate({ search: previous => ({ ...previous, limit: limit + 42 }), replace: true }); }}>Show more documents</Button>}
  </section>;
}