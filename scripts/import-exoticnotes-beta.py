"""Import a fixed public-page snapshot into size-bounded, lazy Beta categories."""
import importlib.util
import json
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location('harvest_exotic', Path(__file__).with_name('harvest-exoticnotes.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def main():
    snapshot = json.loads(Path(sys.argv[1]).read_text())
    directory = Path('src/data/new-documents')
    index = directory / 'index.json'
    categories = [entry for entry in json.loads(index.read_text()) if not entry['key'].startswith('en-')]
    total = 0
    for key, group in snapshot['classes'].items():
        for section, records in group['sections'].items():
            items = []
            for record in records:
                if not module.source_page(record['sourcePage']):
                    raise ValueError('Invalid Exotic Notes provider page')
                items.append({'title': record['title'], 'description': record['description'], 'price': '',
                              'pdfUrl': record['sourcePage'], 'exoticnotesId': record['exoticnotesId'], 'section': section})
            category = 'en-' + key + '-' + section.lower().replace(' ', '-')
            (directory / f'{category}.json').write_text(json.dumps(items, ensure_ascii=False, separators=(',', ':')) + '\n')
            categories.append({'key': category, 'label': group['title'] + ' — ' + section, 'count': len(items)})
            total += len(items)
    index.write_text(json.dumps(categories, ensure_ascii=False, indent=1) + '\n')
    print(f'Imported {total} Exotic Notes public document pages.')


if __name__ == '__main__':
    main()