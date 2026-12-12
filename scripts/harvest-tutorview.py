"""Read-only, resumable public TutorView catalog export; never fetch document bytes.

python3 scripts/harvest-tutorview.py --output /tmp/tutorview-harvest
Only metadata returned without authentication is collected. Links are not proof
of permission to download or redistribute, and are not tested against media routes.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import threading
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit, urlunsplit, quote, parse_qsl
from urllib.request import Request, urlopen

BASE = "https://api.tutorview.net/api/v1/"
SECTIONS = ["Lesson Notes", "Past Papers", "Schemes Of Work", "Holiday Packages", "Other Documents"]


def section(title):
    text = title.lower()
    # Assessment titles take precedence over generic 'learning area' descriptions.
    if re.search(r"\b(holiday|recess|homework|package|workbook)\b", text):
        return "Holiday Packages"
    if re.search(r"\b(scheme\w*|termly plan)\b", text):
        return "Schemes Of Work"
    if re.search(r"\b(exam\w*|mock|assessment|test|past paper\w*|eot|bot|ple|uce|uace)\b|end of term|mid[ -]?term", text):
        return "Past Papers"
    if re.search(r"\b(notes?|syllabus|guide\w*|lesson\w*)\b", text):
        return "Lesson Notes"
    return "Other Documents"


def class_key(name, level):
    text = name.strip().lower()
    nursery = {"baby class": "baby", "middle class": "middle", "top class": "top"}
    if text in nursery:
        return nursery[text]
    words = ["one", "two", "three", "four", "five", "six", "seven"]
    for i, word in enumerate(words, 1):
        if text == f"primary {word}":
            return f"p{i}"
    return re.sub(r"[^a-z0-9]+", "-", f"{level.lower()}-{text}").strip("-")


def safe_link(raw):
    if not raw:
        return ""
    parsed = urlsplit(raw)
    if parsed.scheme != "https" or parsed.hostname != "api.tutorview.net" or parsed.username or parsed.password:
        return ""
    if parsed.path not in ["/api/v1/main/r2_file", "/api/v1/main/r2_file/"]:
        return ""
    # Preserve the provider-returned path; never derive a URL from thumbnail keys.
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(parse_qsl(parsed.query)), ""))


def record(item, info):
    title = re.sub(r"\s+", " ", item.get("name", "")).strip()
    number = item["number"]
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "document"
    source = f"https://tutorview.net/tv-pdf/{slug}?" + urlencode({"id": number, "s": item.get("subject_number", "")})
    link = safe_link(info.get("pdf_url", ""))
    filename = info.get("file_name", "")
    extension = Path(filename).suffix.lower().lstrip(".")
    return {"title": title, "description": f"{title} — TutorView", "price": None,
            "pdfUrl": link, "format": extension, "sourcePage": source, "tutorviewId": item["ID"]}


class PublicAPI:
    def __init__(self, directory):
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.next_request = 0.0

    def get(self, endpoint, **params):
        url = BASE + endpoint + ("?" + urlencode(params) if params else "")
        path = self.directory / (hashlib.sha256(url.encode()).hexdigest() + ".json")
        if path.exists():
            return json.loads(path.read_text())
        for attempt in range(4):
            with self.lock:
                delay = max(0, self.next_request - time.monotonic())
                if delay:
                    time.sleep(delay)
                self.next_request = time.monotonic() + 0.1
            try:
                req = Request(url, headers={"User-Agent": "FreshTeacherCatalogAudit/1.0", "Accept": "application/json"})
                with urlopen(req, timeout=30) as response:
                    if urlsplit(response.url).hostname != "api.tutorview.net":
                        raise ValueError("Unexpected metadata redirect")
                    result = json.loads(response.read(8_000_000))
                temporary = path.with_suffix(".tmp")
                temporary.write_text(json.dumps(result))
                temporary.replace(path)
                return result
            except HTTPError as error:
                if error.code in [401, 403, 404, 410]:
                    return {"_error": f"HTTP {error.code}", "data": None}
                time.sleep(min(30, 2 ** (attempt + 1)))
            except (OSError, ValueError):
                time.sleep(min(30, 2 ** (attempt + 1)))
        return {"_error": "Metadata unavailable after bounded retries", "data": None}

    def pages(self, endpoint, **params):
        rows = []
        for page in range(1, 1001):
            result = self.get(endpoint, page=page, per_page=100, **params)
            if result.get("_error"):
                raise RuntimeError(f"Incomplete {endpoint} page {page}: {result['_error']}")
            batch = result.get("data") or []
            rows.extend(batch)
            if len(batch) < 100:
                return rows, page
        raise RuntimeError("Pagination safety bound reached")


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--output", type=Path, required=True)
    options = args.parse_args()
    output = options.output
    output.mkdir(parents=True, exist_ok=True)
    api = PublicAPI(output / "cache")
    stats = api.get("main/pdf-statistics")
    if not stats.get("data"):
        raise RuntimeError("Public statistics unavailable")
    classes, subject_map = {}, {}
    for level in stats["data"]:
        level_name = level["level"].strip()
        rows, _ = api.pages("main/classes", levelNumber=level["level_number"])
        for cls in rows:
            key = class_key(cls["name"], level_name)
            if key in classes:
                key += "-" + str(cls["ID"])
            classes[key] = {"title": cls["name"].strip(), "total": 0, "found": 0,
                            "sections": {name: [] for name in SECTIONS}}
            subjects, _ = api.pages("main/subjects", classNumber=cls["number"])
            for subject in subjects:
                subject_map[subject["number"]] = key
        print(f"Mapped {level_name}: {len(rows)} classes", flush=True)
    rows, page_count = api.pages("main/pdfs-search", search="")
    unique = {row["number"]: row for row in rows}
    print(f"Catalog: {len(rows)} records, {len(unique)} unique IDs, {page_count} pages", flush=True)
    catalog = {"source": "https://tutorview.net", "generated": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"), "classes": classes}
    issues = []
    linked = 0

    def resolve(item):
        response = api.get("main/pdf-info/" + quote(item["number"], safe=""))
        return item, response.get("data") or {}, response.get("_error")

    with ThreadPoolExecutor(max_workers=4) as pool:
        for done, (item, info, error) in enumerate(pool.map(resolve, unique.values()), 1):
            key = subject_map.get(item.get("subject_number"), "unclassified")
            if key not in classes:
                classes[key] = {"title": "Unclassified Resources", "total": 0, "found": 0,
                                "sections": {name: [] for name in SECTIONS}}
            entry = classes[key]
            entry["found"] += 1
            value = record(item, info)
            entry["sections"][section(value["title"])].append(value)
            # total counts all exported records; found counts distinct discovered IDs.
            entry["total"] += 1
            if value["pdfUrl"]:
                linked += 1
            else:
                issues.append({"tutorviewId": item["ID"], "sourcePage": value["sourcePage"],
                               "reason": error or "No allowlisted public file URL returned"})
            if done % 500 == 0:
                print(f"Resolved {done}/{len(unique)}; provider URLs {linked}; review {len(issues)}", flush=True)
    audit = {"generated": catalog["generated"], "catalogRecords": len(rows), "uniqueRecords": len(unique),
             "pagesRequested": page_count, "statisticsTotal": sum(level["count"] for level in stats["data"]),
             "providerFileUrls": linked, "missingFileUrls": len(issues), "issues": issues,
             "statistics": stats["data"], "notes": [
                 "No document bytes downloaded and no protected-media endpoints requested.",
                 "File URLs are provider-returned metadata, not verified download permission or availability.",
                 "price is null because public metadata does not establish that files are free.",
                 "total is exported records and found is unique discovered records per class.",
                 "Source-native classes are retained; secondary resources are not guessed into S1–S6.",
                 "Sections are keyword classifications, not human-reviewed curriculum assignments."]}
    (output / "tutorview-library.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2))
    (output / "tutorview-audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2))
    print(json.dumps({key: value for key, value in audit.items() if key not in ["issues", "statistics", "notes"]}), flush=True)


if __name__ == "__main__":
    main()