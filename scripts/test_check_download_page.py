#!/usr/bin/env python3
"""Each mutation of index.html / README.md must make check-download-page.py fail; the real files must pass.
Run from the repository root: python3 scripts/test_check_download_page.py"""
import os, pathlib, re, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path.cwd()
CHECK = ROOT / "scripts" / "check-download-page.py"
PAGE = (ROOT / "index.html").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")
SHA = re.search(r'id="sha" data-release="sha256">([0-9a-f]{64})<', PAGE).group(1)
WRONG = "0" * 64


def run(page, readme):
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "index.html").write_text(page, encoding="utf-8")
        (d / "README.md").write_text(readme, encoding="utf-8")
        os.symlink(ROOT / "app-release.apk", d / "app-release.apk")
        return subprocess.run([sys.executable, str(CHECK)], cwd=d, capture_output=True, text=True).returncode


cases = {
    "page: wrong checksum in #sha": (PAGE.replace(f">{SHA}<", f">{WRONG}<"), README),
    "page: wrong #sha plus a correct duplicate": (PAGE.replace(f">{SHA}<", f">{WRONG}<") + f'<p data-release="sha256">{SHA}</p>', README),
    "page: checksum moved off #sha": (PAGE.replace('id="sha" data-release', 'id="other" data-release'), README),
    "page: version only inside a comment": (re.sub(r'<dd data-release="version">[^<]*</dd>', '<dd>2.11.3</dd><!-- <dd data-release="version">2.11.3</dd> -->', PAGE), README),
    "page: prefixed attribute is not a field": (PAGE.replace('data-release="version"', 'x-data-release="version"'), README),
    "page: wrong size": (PAGE.replace('data-release="size">', 'data-release="size">9'), README),
    "page: version differs from README": (PAGE.replace('data-release="version">', 'data-release="version">9.'), README),
    "page: missing date": (PAGE.replace('data-release="date"', 'data-x="date"'), README),
    "readme: wrong current checksum, right digest elsewhere": (PAGE, README.replace(f"`{SHA}`", f"`{WRONG}`") + f"\nOld note: {SHA}\n"),
    "readme: wrong size": (PAGE, re.sub(r"\(\d+\.\d MB\)", "(999.0 MB)", README, count=1)),
    "readme: no current release section": (PAGE, README.replace("### Current release", "### Release")),
    "readme: duplicated version row": (PAGE, README.replace("| Version |", "| Version | 1.0.0 |\n| Version |", 1)),
    "page: a second #sha before the real one": (PAGE.replace('<code id="sha"', f'<code id="sha">{WRONG}</code><code id="sha"'), README),
    "page: repeated id attribute": (PAGE.replace('<code id="sha"', '<code id="x" id="sha"'), README),
    "page: checksum only inside <template>": (PAGE.replace('<code id="sha" data-release="sha256">', '<template><code id="sha" data-release="sha256">').replace(f"{SHA}</code>", f"{SHA}</code></template>"), README),
    "readme: correct section commented out, visible one wrong": (PAGE, README.replace("### Current release", "<!--\n### Current release\n\n| SHA-256 | `" + SHA + "` |\n-->\n### Current release", 1).replace(f"`{SHA}`", f"`{WRONG}`").replace(f"| `{WRONG}` |\n-->", f"| `{SHA}` |\n-->")),
    "readme: whole table commented out": (PAGE, re.sub(r"(### Current release\s*\n)(.*?)(\n## )", lambda m: m.group(1) + "<!--\n" + m.group(2) + "\n-->" + m.group(3), README, count=1, flags=re.S)),
    "readme: size hidden in a comment": (PAGE, re.sub(r"\((\d+\.\d MB)\)", r"(999.0 MB) <!-- (\1) -->", README, count=1)),
    "page: empty date": (re.sub(r'data-release="date">[^<]*<', 'data-release="date"><', PAGE), README),
    "page: not a date": (re.sub(r'data-release="date">[^<]*<', 'data-release="date">soon<', PAGE), README),
    "page: date differs from README": (re.sub(r'data-release="date">[^<]*<', 'data-release="date">1 Jan 1900<', PAGE), README),
    "readme: section inside an indented code fence": (PAGE, re.sub(r"(### Current release\s*\n.*?)(\n## )", lambda m: "  ```\n" + m.group(1) + "\n  ```" + m.group(2), README, count=1, flags=re.S)),
    "readme: date differs from page": (PAGE, re.sub(r"committed \d{4}-\d{2}-\d{2}", "committed 1900-01-01", README, count=1)),
}

failures = []
if run(PAGE, README) != 0:
    failures.append("the real index.html and README.md must pass")
for name, (page, readme) in cases.items():
    if (page, readme) == (PAGE, README):
        failures.append(f"{name}: mutation did not change anything")
    elif run(page, readme) == 0:
        failures.append(f"{name}: passed but must fail")
print(f"{len(cases)} mutations checked")
for f in failures:
    print(f"::error::{f}")
sys.exit(1 if failures else 0)
