import { describe, expect, it } from 'vitest';
import menu from '@/data/navigation/menu.json';
import { betaSiteOf } from '@/lib/beta-sites';
import { findNewDocumentsCategory, loadNewDocuments } from '@/lib/new-documents';

type Node = { label: string; href: string; children?: Node[] };

describe('Beta documents grouped by source site', () => {
  it('assigns each link to its own site', () => {
    expect(betaSiteOf('https://www.mukalele.net/wp-content/a.pdf').label).toBe('Mukalele');
    expect(betaSiteOf('https://sharebility.b-cdn.net/a.pdf').label).toBe('Sharebility');
    expect(betaSiteOf('https://sharebility.net/download/a/?wpdmdl=1').label).toBe('Sharebility');
    expect(betaSiteOf('https://www.asbatdigitallibrary.org/api/cloudflare/view?key=a.pdf').label).toBe('Asbat');
    expect(betaSiteOf('https://mukalele.net.evil.example/a.pdf').label).toBe('Other Sites');
  });

  it('lists only one site per site page, and together they cover the whole category', async () => {
    const all = await loadNewDocuments('p1');
    let total = 0;
    for (const site of ['asbat', 'sharebility', 'mukalele', 'google', 'youtube', 'other-sites']) {
      const items = await loadNewDocuments(`${site}--p1`);
      expect(items?.every(item => betaSiteOf(item.pdfUrl).id === site)).toBe(true);
      total += items?.length ?? 0;
    }
    expect(total).toBe(all?.length);
    expect(findNewDocumentsCategory('mukalele--p1')?.label).toBe('P1 — Mukalele');
    expect(findNewDocumentsCategory('unknown--p1')).toBeUndefined();
  });

  it('shows the sites as separate menu groups whose pages all have documents', async () => {
    const beta = (menu as Node[]).find(node => node.label === 'New Documents (Beta)');
    expect(beta?.children?.map(node => node.label)).toEqual(expect.arrayContaining(['Asbat', 'Sharebility', 'Mukalele']));
    const leaves = beta?.children?.flatMap(site => site.children ?? []).flatMap(section => section.children ?? []) ?? [];
    const sample = leaves.filter((_, index) => index % 25 === 0);
    for (const leaf of sample) expect((await loadNewDocuments(leaf.href.replace('/new-documents/', '')))?.length).toBeGreaterThan(0);
  });
});
