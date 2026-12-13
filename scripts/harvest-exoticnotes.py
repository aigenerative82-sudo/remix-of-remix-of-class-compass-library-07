"""Export sitemap metadata; authorized file-link exports never fetch documents."""
import argparse
import hashlib
import json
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


def file_page(value):
    """Match only provider-listed file URLs, without inventing download links."""
    url = urlsplit(value)
    if (url.scheme != 'https' or url.netloc != 'exoticnotes.com'
            or url.query or url.fragment or '/download/file/' not in url.path):
        return None
    path, extension = url.path.rsplit('.', 1) if '.' in url.path else ('', '')
    if extension.lower() not in ('pdf', 'doc', 'docx', 'pptx', 'xlsx', 'zip'):
        return None
    page = value.replace('/download/file/', '/download/', 1)
    return (page, page.rsplit('.', 1)[0], extension.lower()) if source_page(page) else None


def export(xml, include_file_urls=False):
    listed = {node.text for node in ET.fromstring(xml).iter()
              if node.tag.endswith('}loc') and node.text}
    urls = sorted(value for value in listed if source_page(value))
    file_matches = {}
    if include_file_urls:
        for value in sorted(listed):
            match = file_page(value)
            if match:
                exact, without_extension, extension = match
                page = exact if exact in listed else without_extension
                if page in listed and source_page(page):
                    file_matches.setdefault(page, set()).add((value, extension))
    missing = []
    ambiguous = []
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
        if include_file_urls:
            matches = file_matches.get(source, set())
            if len(matches) == 1:
                item['pdfUrl'], item['format'] = next(iter(matches))
            elif matches:
                ambiguous.append(source)
            else:
                missing.append(source)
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
    if include_file_urls:
        items = [item for group in classes.values() for section in group['sections'].values() for item in section]
        report.update({'fileUrlsIncluded': sum(item['pdfUrl'] is not None for item in items),
                       'formats': dict(Counter(item['format'] for item in items if item['format'])),
                       'missingFileMatches': missing, 'ambiguousFileMatches': ambiguous})
        report['notes'] = [
            'File URLs copied exactly from the public sitemap following the owner\'s confirmation of redistribution permission.',
            'No document file endpoints were requested; current availability and download access are unverified.',
            'Formats come from sitemap filename extensions, not inspected file contents.',
            'Titles are slug-derived; prices and individual class assignments remain unverified.',
            'pdfUrl holds the original file URL, including non-PDF formats; sourcePage remains the provider page.',
            'Beta listings and the file proxy allowlist are unchanged.']
    return snapshot, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sitemap')
    parser.add_argument('output')
    parser.add_argument('--include-file-urls', action='store_true',
                        help='Include exact sitemap-listed file URLs only with redistribution permission.')
    args = parser.parse_args()
    snapshot, report = export(Path(args.sitemap).read_bytes(), args.include_file_urls)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    for name, data in [('exoticnotes-library.json', snapshot), ('exoticnotes-audit.json', report)]:
        (output / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()