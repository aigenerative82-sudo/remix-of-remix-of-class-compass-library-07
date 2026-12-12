#!/usr/bin/env python3
"""Prune only repeated-404/410 Beta documents from a completed health audit.

Dry run: python3 scripts/prune-documents-health.py --results /tmp/beta-health/results.json --expected 557
Apply:   python3 scripts/prune-documents-health.py --results /tmp/beta-health/results.json --expected 557 --apply

The complete current catalog must exactly match the audited catalog. Review,
available, and unchecked entries are never removed.
"""
import argparse
from collections import Counter
import json
from pathlib import Path


def prune(catalog: Path, results_path: Path, expected=None, apply=False):
    rows = json.loads(results_path.read_text())
    if not isinstance(rows, list):
        raise ValueError("Health results must be a list")

    report_keys = Counter()
    statuses = {}
    for row in rows:
        key = (row.get("category"), row.get("title"), row.get("url"))
        category, title, url = key
        if not isinstance(title, str) or not isinstance(category, str) or not category or not isinstance(url, str) or not url:
            raise ValueError(f"Invalid health result: {key!r}")
        report_keys[key] += 1
        statuses[key] = row.get("status")
    if any(count != 1 for count in report_keys.values()):
        raise ValueError("Health results contain duplicate catalog entries")

    missing = {key for key, status in statuses.items() if status == "confirmed_missing"}
    if expected is not None and len(missing) != expected:
        raise ValueError(f"Expected {expected} confirmed-missing entries, found {len(missing)}")

    categories = json.loads((catalog / "index.json").read_text())
    current_keys = Counter()
    documents = {}
    for category in categories:
        key = category["key"]
        items = json.loads((catalog / f"{key}.json").read_text())
        documents[key] = items
        for item in items:
            current_keys[(key, item.get("title"), item.get("pdfUrl"))] += 1

    if current_keys != report_keys:
        raise ValueError("Catalog differs from the audited snapshot; run a fresh health check before pruning")

    removed_by_category = Counter(key[0] for key in missing)
    writes = []
    for category in categories:
        key = category["key"]
        if removed_by_category[key]:
            kept = [item for item in documents[key] if (key, item.get("title"), item.get("pdfUrl")) not in missing]
            documents[key] = kept
            writes.append((catalog / f"{key}.json", json.dumps(kept, separators=(",", ":")) + "\n"))
        category["count"] = len(documents[key])
    writes.append((catalog / "index.json", json.dumps(categories, indent=1) + "\n"))

    if apply:
        for path, content in writes:
            path.write_text(content)

    return {
        "dryRun": not apply,
        "auditedDocuments": len(rows),
        "removed": len(missing),
        "remaining": len(rows) - len(missing),
        "affectedCategories": len(removed_by_category),
        "removedByCategory": dict(sorted(removed_by_category.items())),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=Path("src/data/new-documents"))
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--expected", type=int)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    summary = prune(args.catalog, args.results, expected=args.expected, apply=args.apply)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
