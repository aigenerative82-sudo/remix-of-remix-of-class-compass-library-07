#!/usr/bin/env python3
"""Read-only, resumable Beta catalog audit. Never modifies catalog or menu files.

Run: python3 scripts/check-documents-health.py --output /tmp/beta-health
Reports describe public availability at check time, not permanent deletion.
"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import threading
import time
from urllib.parse import quote, urlsplit
import requests

LOCAL = threading.local()
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; DocumentHealthCheck/1.0)"}


def probe(url, method):
    if not hasattr(LOCAL, "session"):
        LOCAL.session = requests.Session()
    headers = dict(HEADERS)
    if method == "GET":
        headers["Range"] = "bytes=0-4095"
    try:
        with LOCAL.session.request(method, url, headers=headers, timeout=(4, 8),
                                   allow_redirects=True, stream=True) as response:
            body = next(response.iter_content(4096), b"") if method == "GET" else b""
            return {"httpStatus": response.status_code, "finalUrl": response.url,
                    "contentType": response.headers.get("Content-Type", ""),
                    "body": body.decode("utf-8", errors="replace"), "error": ""}
    except requests.RequestException as error:
        return {"httpStatus": 0, "finalUrl": url, "contentType": "", "body": "",
                "error": type(error).__name__}


def check(entry, request=probe, pause=time.sleep):
    url = entry["url"]
    host = urlsplit(url).hostname or ""
    youtube = host in {"youtu.be", "youtube.com", "www.youtube.com"}
    target = "https://www.youtube.com/oembed?url=" + quote(url, safe="") + "&format=json" if youtube else url
    observations = []
    missing = 0
    result = {**entry, "checkedAt": datetime.now(timezone.utc).isoformat()}
    for attempt in range(3):
        response = request(target, "GET" if youtube else "HEAD")
        status = response["httpStatus"]
        html = "html" in response["contentType"].lower()
        if not youtube and (not 200 <= status < 300 or html):
            response = request(target, "GET")
            status = response["httpStatus"]
            html = "html" in response["contentType"].lower()
        observations.append(status)
        if 200 <= status < 300 and not html:
            result.update(status="available", reason="Public endpoint responded successfully; playback/file integrity not exhaustively tested.")
            break
        if status in (404, 410):
            missing += 1
            if missing >= 2:
                result.update(status="confirmed_missing", reason="Public endpoint returned 404/410 on two separate attempts; private Google files may appear missing.")
                break
        if attempt < 2:
            pause(0.5 * (attempt + 1))
    else:
        result.update(status="review", reason="Access restriction, HTML/interstitial, rate limit, server error or network failure; not proof of deletion.")
    result.update({key: value for key, value in response.items() if key != "body"})
    result["observations"] = observations
    return result


def entries(directory):
    output = []
    for path in sorted(directory.glob("*.json")):
        if path.name == "index.json":
            continue  # category metadata is not a document
        for index, item in enumerate(json.loads(path.read_text())):
            url = item.get("pdfUrl", "")
            output.append({"category": path.stem, "index": index, "title": item.get("title", ""),
                           "url": url, "host": urlsplit(url).hostname or ""})
    return output


def write_reports(output, catalog, checked):
    rows = []
    for entry in catalog:
        result = checked.get(entry["url"])
        rows.append({**entry, **(result or {"status": "not_checked", "reason": "Run time budget exhausted; resume to check."})})
    counts = Counter(row["status"] for row in rows)
    hosts = defaultdict(Counter)
    for row in rows:
        hosts[row["host"]][row["status"]] += 1
    summary = {"generatedAt": datetime.now(timezone.utc).isoformat(), "totalDocuments": len(rows),
               "uniqueUrls": len({row["url"] for row in rows}), "counts": dict(counts),
               "hosts": {host: dict(count) for host, count in sorted(hosts.items())},
               "catalogModified": False}
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (output / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
    fields = ["category", "index", "title", "url", "host", "status", "httpStatus", "finalUrl", "contentType", "reason", "checkedAt", "error"]
    for filename, selected in [("all-links.csv", rows), ("missing-links.csv", [r for r in rows if r["status"] == "confirmed_missing"]),
                                ("review-links.csv", [r for r in rows if r["status"] in ("review", "not_checked")])]:
        with (output / filename).open("w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(selected)
    text = ["# Beta document health report", "", f"Checked at: {summary['generatedAt']}",
            f"Documents: {len(rows):,}. Unique URLs: {summary['uniqueUrls']:,}.", "",
            "No catalog documents were removed or changed.", "",
            "Available means a public endpoint responded, not a complete file-integrity or playback guarantee.",
            "Confirmed missing means repeated 404/410 responses, not proof of permanent deletion; private Google files can return 404.",
            "Review includes access restrictions, HTML/interstitials, transient failures and incomplete checks. Do not prune these.", "",
            "| Host | Available | Repeated 404/410 | Review | Not checked |", "|---|---:|---:|---:|---:|"]
    for host, count in sorted(hosts.items()):
        text.append(f"| {host} | {count['available']} | {count['confirmed_missing']} | {count['review']} | {count['not_checked']} |")
    (output / "report.md").write_text("\n".join(text) + "\n")
    print(json.dumps(summary, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=Path("src/data/new-documents"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-seconds", type=int, default=3000)
    parser.add_argument("--retry-review", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    catalog = entries(args.catalog)
    checkpoint = args.output / "checkpoint.jsonl"
    checked = {}
    if checkpoint.exists():
        for line in checkpoint.read_text().splitlines():
            try:
                row = json.loads(line)
                if not args.retry_review or row["status"] != "review":
                    checked[row["url"]] = row
            except json.JSONDecodeError:
                continue  # recover a partially written final checkpoint
    groups = defaultdict(dict)
    for entry in catalog:
        if entry["url"] not in checked:
            host = entry["host"].removeprefix("www.")
            groups[host][entry["url"]] = entry
    deadline = time.monotonic() + args.max_seconds
    lock = threading.Lock()
    print(f"Auditing {len(catalog)} documents; resuming {len(checked)} results.", flush=True)
    with checkpoint.open("a") as sink:
        def run_host(host, group):
            workers = 2 if host == "sharebility.net" else (8 if host == "asbatdigitallibrary.org" else 4)
            def work(entry):
                if time.monotonic() >= deadline:
                    return
                result = check(entry)
                with lock:
                    checked[entry["url"]] = result
                    sink.write(json.dumps(result, ensure_ascii=False) + "\n")
                    sink.flush()
                    if len(checked) % 1000 == 0:
                        print(f"Completed {len(checked)} URLs", flush=True)
                time.sleep(0.2 if host == "sharebility.net" else 0.05)
            with ThreadPoolExecutor(max_workers=workers) as pool:
                for _ in pool.map(work, group.values()):
                    pass
            print(f"Finished host {host}", flush=True)
        with ThreadPoolExecutor(max_workers=len(groups) or 1) as pool:
            for future in as_completed([pool.submit(run_host, host, group) for host, group in groups.items()]):
                future.result()
    write_reports(args.output, catalog, checked)


if __name__ == "__main__":
    main()