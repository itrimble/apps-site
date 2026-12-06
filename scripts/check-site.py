#!/usr/bin/env python3
"""Static checks for apps.remnantsecurity.com.

Standard library only. Fails when a required file is missing, when a relative
link or asset in any HTML page does not resolve, when the CNAME is wrong, or
when a page carries an internal network address.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED = ["CNAME", "index.html", "styles.css", "robots.txt", "sitemap.xml"]
INTERNAL = re.compile(r"\b192\.168\.\d{1,3}\.\d{1,3}\b|\b100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b|[\w-]+\.local\b")
ATTR = re.compile(r"(?:href|src)=\"([^\"]+)\"")

problems = []

for name in REQUIRED:
    if not os.path.isfile(os.path.join(ROOT, name)):
        problems.append(f"missing required file: {name}")

cname = os.path.join(ROOT, "CNAME")
if os.path.isfile(cname):
    host = open(cname, encoding="utf-8").read().strip()
    if host != "apps.remnantsecurity.com":
        problems.append(f"CNAME is {host!r}, expected 'apps.remnantsecurity.com'")

def resolves(base, target):
    path = target.split("#")[0].split("?")[0]
    if path.startswith("/"):
        path = path[1:]
        base = ROOT
    candidate = os.path.normpath(os.path.join(base, path))
    if os.path.isdir(candidate):
        return os.path.isfile(os.path.join(candidate, "index.html"))
    if os.path.isfile(candidate):
        return True
    if not os.path.splitext(candidate)[1]:
        return os.path.isfile(candidate + ".html")
    return False

checked = 0
for dirpath, _dirs, files in os.walk(ROOT):
    if ".git" in dirpath:
        continue
    for f in files:
        if not f.endswith(".html"):
            continue
        page = os.path.join(dirpath, f)
        text = open(page, encoding="utf-8", errors="replace").read()
        rel = os.path.relpath(page, ROOT)
        for target in ATTR.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "tel:", "data:", "#", "//")):
                continue
            checked += 1
            if not resolves(dirpath, target):
                problems.append(f"{rel}: unresolved link {target}")
        hit = INTERNAL.search(text)
        if hit:
            problems.append(f"{rel}: internal address {hit.group(0)!r}")

if problems:
    print("FAIL")
    for p in problems:
        print("  " + p)
    sys.exit(1)
print(f"OK: required files present, {checked} relative links resolve, no internal addresses")
