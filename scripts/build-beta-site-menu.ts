// Regenerates the "New Documents (Beta)" side-menu branch grouped by source site: bun scripts/build-beta-site-menu.ts
import { readFileSync, writeFileSync } from 'node:fs';
import { BETA_SITES, OTHER_BETA_SITE, betaSiteOf } from '../src/lib/beta-sites';
import { isVisibleDocument } from '../src/lib/document-formats';
import { isLibraryDownloadLink } from '../src/lib/test-document-proxy';
import { youtubeLesson } from '../src/lib/youtube-links';
import { tutorviewSource } from '../src/lib/tutorview';
import { exoticnotesSource } from '../src/lib/exoticnotes';

type Node = { label: string; href: string; children?: Node[] };
const menuPath = 'src/data/navigation/menu.json';
const menu = JSON.parse(readFileSync(menuPath, 'utf8')) as Node[];
const beta = menu.find(node => node.label === 'New Documents (Beta)');
if (!beta?.children) throw new Error('Beta menu branch not found');

// Sections and their categories come from the existing branch, whether it is already grouped by site or not.
const grouped = beta.children.every(node => node.children?.every(child => child.children));
const sections = (grouped ? beta.children[0]?.children ?? [] : beta.children).map(section => ({ label: section.label, keys: [] as { key: string; label: string }[] }));
const seen = new Set<string>();
for (const top of grouped ? beta.children : [beta]) for (const section of top.children ?? []) for (const leaf of section.children ?? []) {
  const key = leaf.href.replace('/new-documents/', '').split('--').pop() ?? '';
  const target = sections.find(entry => entry.label === section.label) ?? sections[sections.push({ label: section.label, keys: [] }) - 1];
  if (!seen.has(key) && target) { seen.add(key); target.keys.push({ key, label: leaf.label }); }
}

const counts = new Map<string, number>();
// Imported fixed snapshots may introduce categories not present in the previous menu.
const categories = JSON.parse(readFileSync('src/data/new-documents/index.json', 'utf8')) as { key: string; label: string }[];
for (const entry of categories.filter(entry => entry.key.startsWith('tv-') || entry.key.startsWith('en-'))) {
  if (seen.has(entry.key)) continue;
  const label = entry.key.startsWith('en-') ? 'Exotic Notes Categories' : 'TutorView Classes';
  let section = sections.find(section => section.label === label);
  if (!section) { section = { label, keys: [] }; sections.push(section); }
  section.keys.push(entry); seen.add(entry.key);
}
for (const key of seen) {
  const items = JSON.parse(readFileSync(`src/data/new-documents/${key}.json`, 'utf8')) as { title: string; pdfUrl: string }[];
  for (const item of items) {
    if (!(exoticnotesSource(item as never) || tutorviewSource(item as never) || isVisibleDocument(item as never) || isLibraryDownloadLink(item.pdfUrl) || youtubeLesson(item.pdfUrl))) continue;
    const id = `${betaSiteOf(item.pdfUrl).id}--${key}`;
    counts.set(id, (counts.get(id) ?? 0) + 1);
  }
}

beta.children = [...BETA_SITES, OTHER_BETA_SITE].map(site => ({
  label: site.label, href: '#',
  children: sections.map(section => ({
    label: section.label, href: '#',
    children: section.keys.filter(entry => counts.has(`${site.id}--${entry.key}`)).map(entry => ({ label: entry.label, href: `/new-documents/${site.id}--${entry.key}` })),
  })).filter(section => section.children.length),
})).filter(site => site.children.length);
const original = readFileSync(menuPath, 'utf8');
writeFileSync(menuPath, JSON.stringify(menu, null, /^\[\n {2}/.test(original) ? 2 : 1) + '\n');
for (const site of beta.children) console.log(site.label, site.children?.map(s => `${s.label}:${s.children?.length}`).join(' '));
