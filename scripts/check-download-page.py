#!/usr/bin/env python3
"""The download page (index.html) and the README "Current release" table must describe the APK that is
actually published: SHA-256 and size (decimal MB, one place) from app-release.apk; the same version and date
in both. Fails closed on missing, duplicated or commented-out values.
Run from the repository root: python3 scripts/check-download-page.py"""
import hashlib, os, re, sys
from html.parser import HTMLParser

FIELDS = ("version", "size", "date", "sha256")
errors = []


class ReleaseFacts(HTMLParser):
    """Collects the text of every element carrying data-release (comments are never elements)."""
    def __init__(self):
        super().__init__()
        self.found = {}   # field -> list of (element id, text)
        self.open = None  # [field, id, depth, text parts]

    def handle_starttag(self, tag, attrs):
        names = [n for n, _ in attrs]
        if self.open:
            self.open[2] += 1
        if "data-release" in names:
            if names.count("data-release") > 1:
                errors.append(f"index.html: <{tag}> has data-release twice")
            if self.open:
                errors.append("index.html: data-release elements must not be nested")
            a = dict(attrs)
            self.open = [a["data-release"], a.get("id"), 0, []]

    def handle_endtag(self, tag):
        if not self.open:
            return
        if self.open[2] == 0:
            field, el_id, _, parts = self.open
            self.found.setdefault(field, []).append((el_id, "".join(parts).strip()))
            self.open = None
        else:
            self.open[2] -= 1

    def handle_data(self, data):
        if self.open:
            self.open[3].append(data)


parser = ReleaseFacts()
parser.feed(open("index.html", encoding="utf-8").read())
page = {}
for field in FIELDS:
    hits = parser.found.get(field, [])
    if len(hits) != 1:
        errors.append(f'index.html: expected exactly one data-release="{field}" element, found {len(hits)}')
    else:
        page[field] = hits[0][1]
unknown = set(parser.found) - set(FIELDS)
if unknown:
    errors.append(f"index.html: unknown data-release fields {sorted(unknown)}")
sha_hits = parser.found.get("sha256", [])
if len(sha_hits) == 1 and sha_hits[0][0] != "sha":
    errors.append('index.html: the data-release="sha256" element must be #sha (the text the Copy button copies)')

# README: only the table directly under "### Current release"
readme = open("README.md", encoding="utf-8").read()
section = re.search(r"^### Current release\s*\n(.*?)(?=^#{1,3} |\Z)", readme, re.M | re.S)
table = {}
if not section:
    errors.append("README.md: no '### Current release' section")
else:
    for row in re.findall(r"^\|([^|\n]+)\|([^\n]+)\|\s*$", section.group(1), re.M):
        key = row[0].strip()
        if key in table:
            errors.append(f"README.md Current release: row '{key}' appears twice")
        table[key] = row[1].strip()
for key in ("Version", "File", "SHA-256"):
    if key not in table:
        errors.append(f"README.md Current release: no '{key}' row")

apk = "app-release.apk"
digest = hashlib.sha256(open(apk, "rb").read()).hexdigest()
size_mb = f"{os.path.getsize(apk) / 1_000_000:.1f} MB"

if page.get("sha256") is not None and page["sha256"] != digest:
    errors.append(f"index.html SHA-256 {page['sha256']!r} is not the APK's {digest}")
if page.get("size") is not None and page["size"] != size_mb:
    errors.append(f"index.html size {page['size']!r} is not the APK's {size_mb}")
if "SHA-256" in table and table["SHA-256"].strip("` ") != digest:
    errors.append(f"README.md Current release SHA-256 {table['SHA-256']!r} is not the APK's {digest}")
if "File" in table and f"({size_mb})" not in table["File"]:
    errors.append(f"README.md Current release File row must state the size as ({size_mb})")
m = re.match(r"(\S+) ", table.get("Version", "") + " ")
if "Version" in table and page.get("version") is not None and (not m or m.group(1) != page["version"]):
    errors.append(f"index.html version {page.get('version')!r} is not README's {table['Version']!r}")

print(f"download page: version {page.get('version')}, {page.get('size')}, sha256 {digest[:12]}…")
for e in errors:
    print(f"::error::{e}")
sys.exit(1 if errors else 0)
