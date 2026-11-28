#!/usr/bin/env python3
"""Pre-download ESP32 Arduino core tools from Espressif's mirror (dl.espressif.com)
instead of GitHub, then `arduino-cli core install` uses the cached files.

usage: python3 tools/esp32_mirror_download.py 3.3.12
"""
import hashlib, json, os, subprocess, sys

VERSION = sys.argv[1] if len(sys.argv) > 1 else "3.3.12"
HOST = "arm64-apple-darwin"
A15 = os.path.expanduser("~/Library/Arduino15")
STAGING = os.path.join(A15, "staging", "packages")
idx = json.load(open(os.path.join(A15, "package_esp32_index.json")))

pkg = idx["packages"][0]
plat = next(p for p in pkg["platforms"] if p["version"] == VERSION)
tools = {(t["name"], t["version"]): t for t in pkg["tools"]}

items = [(plat["url"], plat["archiveFileName"], plat["checksum"])]
for dep in plat["toolsDependencies"]:
    if dep["packager"] != "esp32":
        continue
    t = tools[(dep["name"], dep["version"])]
    s = next((s for s in t["systems"] if s["host"] == HOST), None)
    if s:
        items.append((s["url"], s["archiveFileName"], s["checksum"]))

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

os.makedirs(STAGING, exist_ok=True)
for url, name, checksum in items:
    want = checksum.split(":", 1)[1].lower()
    dst = os.path.join(STAGING, name)
    if os.path.exists(dst) and sha256(dst) == want:
        print("ok (cached)", name)
        continue
    mirror = url.replace("https://github.com/", "https://dl.espressif.com/github_assets/")
    print("download", name)
    for src in (mirror, url):
        if os.path.exists(dst):
            os.remove(dst)
        if subprocess.call(["curl", "-fL", "--retry", "3", "-o", dst, src]) == 0 and sha256(dst) == want:
            print("ok", name)
            break
    else:
        sys.exit("FAILED: " + name)

print(f"\nall files ready. now run:\n  arduino-cli core install esp32:esp32@{VERSION}")
