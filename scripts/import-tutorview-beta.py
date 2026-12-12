"""Import a fixed metadata snapshot; Beta links only open provider pages."""
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit, parse_qs


def beta_items(group):
    items = []
    for section, records in group['sections'].items():
        for record in records:
            source = record['sourcePage']
            url = urlsplit(source)
            if not (url.scheme == 'https' and url.netloc == 'tutorview.net'
                    and url.path.startswith('/tv-pdf/') and parse_qs(url.query).get('id')):
                raise ValueError('Invalid TutorView source page')
            items.append({'title': record['title'], 'description': record['description'],
                          'price': '', 'pdfUrl': source, 'tutorviewId': record['tutorviewId'],
                          'section': section})
    return items


def main():
    snapshot = json.loads(Path(sys.argv[1]).read_text())
    directory = Path('src/data/new-documents')
    index = directory / 'index.json'
    categories = [entry for entry in json.loads(index.read_text()) if not entry['key'].startswith('tv-')]
    total = 0
    for key, group in snapshot['classes'].items():
        items = beta_items(group)
        assert len(items) == group['found']
        if not items:
            continue
        category = f'tv-{key}'
        (directory / f'{category}.json').write_text(json.dumps(items, ensure_ascii=False, separators=(',', ':')) + '\n')
        categories.append({'key': category, 'label': group['title'], 'count': len(items)})
        total += len(items)
    index.write_text(json.dumps(categories, indent=1, ensure_ascii=False) + '\n')
    print(f'Imported {total} metadata records; all Beta links point to TutorView pages.')


if __name__ == '__main__':
    main()