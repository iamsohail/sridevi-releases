#!/usr/bin/env python3
"""The download page (index.html) must describe the APK that is actually published.
Checks: SHA-256 and size match app-release.apk; version matches the README "Current release" table.
Run from the repository root: python3 scripts/check-download-page.py"""
import hashlib, os, re, sys

page = open("index.html", encoding="utf-8").read()
readme = open("README.md", encoding="utf-8").read()
facts = dict(re.findall(r'data-release="(\w+)"[^>]*>([^<]+)<', page))
errors = []
for key in ("version", "size", "date", "sha256"):
    if key not in facts:
        errors.append(f'index.html: no data-release="{key}" element')

apk = "app-release.apk"
digest = hashlib.sha256(open(apk, "rb").read()).hexdigest()
size_mb = f"{os.path.getsize(apk) / 1_000_000:.1f} MB"
if facts.get("sha256", "").strip() != digest:
    errors.append(f"index.html SHA-256 {facts.get('sha256')!r} is not the APK's {digest}")
if facts.get("size", "").strip() != size_mb:
    errors.append(f"index.html size {facts.get('size')!r} is not the APK's {size_mb}")
m = re.search(r"^\| Version \| (\S+) ", readme, re.M)
if not m:
    errors.append("README.md: no '| Version | X.Y.Z ...' row in Current release")
elif facts.get("version", "").strip() != m.group(1):
    errors.append(f"index.html version {facts.get('version')!r} is not README's {m.group(1)}")
if digest not in readme:
    errors.append("README.md: Current release SHA-256 is not the APK's")

print(f"download page: version {facts.get('version')}, {facts.get('size')}, sha256 {digest[:12]}…")
for e in errors:
    print(f"::error::{e}")
sys.exit(1 if errors else 0)
