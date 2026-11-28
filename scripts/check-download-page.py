#!/usr/bin/env python3
"""The download page (index.html) and the README "Current release" table must describe the APK that is
actually published: SHA-256 and size (decimal MB, one place) from app-release.apk; the same version and date
in both (the README states the date as "committed YYYY-MM-DD" in the Version row). Fails closed on missing,
duplicated, commented-out or inert (<template>) values, and on more than one #sha.
Run from the repository root: python3 scripts/check-download-page.py"""
import datetime, hashlib, os, re, sys
from html.parser import HTMLParser

FIELDS = ("version", "size", "date", "sha256")
errors = []


class ReleaseFacts(HTMLParser):
    """Collects the text of every element carrying data-release (comments are never elements)."""
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self):
        super().__init__()
        self.found = {}   # field -> list of (element id, text)
        self.open = None  # [field, id, depth, text parts]
        self.sha_ids = 0  # elements with id="sha", document-wide
        self.template = 0  # depth inside <template> (inert content: not a live Copy target)

    def handle_starttag(self, tag, attrs):
        names = [n for n, _ in attrs]
        dupes = sorted({n for n in names if names.count(n) > 1})
        if dupes:
            errors.append(f"index.html: <{tag}> repeats attribute(s) {dupes}")
        if dict(attrs).get("id") == "sha":
            self.sha_ids += 1
            if self.template:
                errors.append("index.html: #sha is inside <template> (not on the page)")
        if tag == "template":
            self.template += 1
        if tag in self.VOID:
            if "data-release" in names:
                errors.append(f"index.html: data-release on empty <{tag}>")
            return
        if self.open:
            self.open[2] += 1
        if "data-release" in names:
            if self.template:
                errors.append("index.html: a data-release element is inside <template> (not on the page)")
            if names.count("data-release") > 1:
                errors.append(f"index.html: <{tag}> has data-release twice")
            if self.open:
                errors.append("index.html: data-release elements must not be nested")
            a = dict(attrs)
            self.open = [a["data-release"], a.get("id"), 0, []]

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        if tag == "template" and self.template:
            self.template -= 1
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
if parser.sha_ids != 1:
    errors.append(f'index.html: expected exactly one id="sha" (the Copy target), found {parser.sha_ids}')

# README: only the table directly under "### Current release"
readme = open("README.md", encoding="utf-8").read()
# What GitHub renders: drop HTML comments and fenced code blocks before reading the table.
readme = re.sub(r"<!--.*?-->", "", readme, flags=re.S)
# Fences may be indented up to three spaces (CommonMark); the closing fence uses the same character.
readme = re.sub(r"^ {0,3}(`{3,}|~{3,}).*?^ {0,3}\1[^\n]*$", "", readme, flags=re.M | re.S)
sections = re.findall(r"^### Current release\s*\n(.*?)(?=^#{1,3} |\Z)", readme, re.M | re.S)
section = sections[0] if len(sections) == 1 else None
table = {}
if len(sections) != 1:
    errors.append(f"README.md: expected one '### Current release' section, found {len(sections)}")
else:
    for row in re.findall(r"^\|([^|\n]+)\|([^\n]+)\|\s*$", section, re.M):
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

# Release date: page "9 Oct 2026" must be a real date equal to README "committed YYYY-MM-DD".
page_date = readme_date = None
try:
    page_date = datetime.datetime.strptime(page.get("date", ""), "%d %b %Y").date()
except ValueError:
    errors.append(f"index.html date {page.get('date')!r} is not a date like '9 Oct 2026'")
d = re.search(r"\bcommitted (\d{4}-\d{2}-\d{2})\b", table.get("Version", ""))
if not d:
    errors.append("README.md Current release Version row must say 'committed YYYY-MM-DD'")
else:
    readme_date = datetime.date.fromisoformat(d.group(1))
if page_date and readme_date and page_date != readme_date:
    errors.append(f"index.html date {page_date} is not README's {readme_date}")

print(f"download page: version {page.get('version')}, {page.get('size')}, sha256 {digest[:12]}…")
for e in errors:
    print(f"::error::{e}")
sys.exit(1 if errors else 0)
