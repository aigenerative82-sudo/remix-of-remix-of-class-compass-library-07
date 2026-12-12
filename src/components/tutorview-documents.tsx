import { useMemo, useState } from 'react';
import { DocumentSearchInput } from './document-search-input';
import { Button } from './ui/button';
import { searchDocuments } from '@/lib/document-search';
import { resourceTitle, type ResourceRecord } from '@/lib/resources';
import { tutorviewSource } from '@/lib/tutorview';

export function TutorviewDocuments({ title, items }: { title: string; items: ResourceRecord[] }) {
  const [query, setQuery] = useState('');
  const [limit, setLimit] = useState(42);
  const matches = useMemo(() => searchDocuments(items, query), [items, query]);
  return <section className="container mt-5">
    <h1>{title}</h1>
    <p>TutorView catalog metadata for Beta testing. Open documents on TutorView, where sign-in, payment or permission may be required. File availability has not been verified.</p>
    <DocumentSearchInput query={query} onChange={value => { setQuery(value); setLimit(42); }} />
    <p role="status">{matches.length.toLocaleString()} documents</p>
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {matches.slice(0, limit).map((item, index) => <article className="dg-card" key={`${item.pdfUrl}-${index}`}>
        <div className="dg-card-body">
          <h2>{resourceTitle(item)}</h2><p>{item.description}</p>
          {tutorviewSource(item) && <Button asChild variant="source" size="source"><a href={tutorviewSource(item) ?? ''} target="_blank" rel="noopener noreferrer">Open on TutorView</a></Button>}
        </div>
      </article>)}
    </div>
    {matches.length > limit && <Button variant="source" size="source" onClick={() => setLimit(value => value + 42)}>Show more documents</Button>}
  </section>;
}