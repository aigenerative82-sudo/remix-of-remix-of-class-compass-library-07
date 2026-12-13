"""Export the public sitemap only; never request or expose gated file endpoints."""
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit


def source_page(value):
    url = urlsplit(value)
    parts = url.path.strip('/').split('/')
    return (url.scheme == 'https' and url.netloc == 'exoticnotes.com'
            and not url.query and not url.fragment and len(parts) >= 3
            and parts[0] in ('notes', 'papers', 'schemes-of-work', 'books')
            and parts[-2] == 'download' and 'file' not in parts)


def export(xml):
    urls = sorted({node.text for node in ET.fromstring(xml).iter()
                   if node.tag.endswith('}loc') and node.text and source_page(node.text)})
    classes = {}
    sections = {'notes': 'Lesson Notes', 'papers': 'Past Papers',
                'schemes-of-work': 'Schemes Of Work', 'books': 'Other Documents'}
    for source in urls:
        parts = urlsplit(source).path.strip('/').split('/')
        group = '-'.join(parts[1:-2]) or 'books'
        label = {'primary': 'Primary', 'nursery': 'Nursery', 'secondary-o-level': 'Secondary O-Level',
                 'secondary-a-level': 'Secondary A-Level', 'university': 'University',
                 'books': 'Reference Books & Syllabi'}.get(group, group.replace('-', ' ').title())
        entry = classes.setdefault(group, {'title': label, 'total': 0, 'found': 0, 'sections': {}})
        title = unquote(parts[-1]).replace('-', ' ')
        item = {'title': title, 'description': 'Title derived from the public sitemap page address; open the provider page for full details.',
                'price': None, 'pdfUrl': None, 'format': None, 'sourcePage': source,
                'exoticnotesId': hashlib.sha256(source.encode()).hexdigest()[:20]}
        entry['sections'].setdefault(sections[parts[0]], []).append(item)
        entry['total'] += 1
        entry['found'] += 1
    generated = datetime.now(timezone.utc).isoformat()
    snapshot = {'source': 'https://exoticnotes.com/sitemap.xml', 'generated': generated, 'classes': classes}
    report = {'source': snapshot['source'], 'generated': generated, 'uniqueDocumentPages': len(urls),
              'groups': {key: value['found'] for key, value in classes.items()},
              'sections': dict(Counter(section for group in classes.values() for section, items in group['sections'].items() for _ in items)),
              'notes': ['Public sitemap metadata only; titles are derived from URL slugs.',
                        'Groups preserve source levels; individual classes have not been verified.',
                        'Price and format are unknown. No file endpoints were requested or exported.',
                        'Open sourcePage on Exotic Notes for previews and permitted downloads.']}
    return snapshot, report


def main():
    snapshot, report = export(Path(sys.argv[1]).read_bytes())
    output = Path(sys.argv[2])
    output.mkdir(parents=True, exist_ok=True)
    for name, data in [('exoticnotes-library.json', snapshot), ('exoticnotes-audit.json', report)]:
        (output / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()