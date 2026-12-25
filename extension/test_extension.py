#!/usr/bin/env python3
"""
Automated validation suite for Lexrail ScreenShield (Manifest V3).
Validates manifest.json, icon dimensions, font assets, CSP safety, JS syntax,
packaged CWS ZIP cleanliness, and CHROMEWEBSTORE.md alignment.
"""

import json
import re
import subprocess
import sys
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from PIL import Image

EXT_DIR = Path(__file__).resolve().parent
REPO_ROOT = EXT_DIR.parent
ZIP_DIR = REPO_ROOT / "dist-extension"


class InlineCheckParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inline_scripts = []
        self.inline_handlers = []

    def handle_starttag(self, tag, attrs):
        attr_dict = dict(attrs)
        if tag.lower() == "script" and not attr_dict.get("src"):
            self.inline_scripts.append(attr_dict)
        for k in attr_dict:
            if k.lower().startswith("on"):
                self.inline_handlers.append((tag, k))


def assert_ok(cond, msg):
    if not cond:
        print(f"[FAIL] {msg}")
        sys.exit(1)
    print(f"[PASS] {msg}")


def main():
    manifest_path = EXT_DIR / "manifest.json"
    assert_ok(manifest_path.exists(), "manifest.json exists")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    # 1. Manifest V3 rules
    assert_ok(manifest.get("manifest_version") == 3, "manifest_version == 3")
    desc = manifest.get("description", "")
    assert_ok(0 < len(desc) <= 132, f"manifest description length {len(desc)} <= 132")
    assert_ok("host_permissions" not in manifest, "no broad host_permissions at install time")
    perms = manifest.get("permissions", [])
    assert_ok("tabs" not in perms, "no unnecessary 'tabs' permission (uses activeTab)")
    assert_ok(set(perms) == {"activeTab", "scripting", "storage"}, f"minimal permissions: {perms}")
    assert_ok(
        set(manifest.get("optional_host_permissions", [])) == {"https://*/*", "http://*/*"},
        "optional_host_permissions scoped for per-domain Auto-Protect",
    )
    assert_ok("action" in manifest and manifest["action"].get("default_popup"), "action.default_popup declared")
    assert_ok("service_worker" in manifest.get("background", {}), "background.service_worker declared")

    # 2. Icon files and exact pixel dimensions
    icons = manifest.get("icons", {})
    default_icons = manifest["action"].get("default_icon", {})
    assert_ok(icons == default_icons and len(icons) == 4, "icons and action.default_icon match (16/32/48/128)")
    for size_str, rel_path in icons.items():
        p = EXT_DIR / rel_path
        assert_ok(p.exists(), f"icon exists: {rel_path}")
        with Image.open(p) as im:
            expected = (int(size_str), int(size_str))
            assert_ok(im.size == expected, f"icon {rel_path} dimensions == {expected}")

    # 3. Bundled font files referenced in shield.js
    shield_src = (EXT_DIR / "content" / "shield.js").read_text(encoding="utf-8")
    font_files = sorted(set(re.findall(r'file:\s*"([^"]+\.woff2)"', shield_src)))
    assert_ok(len(font_files) == 9, f"9 Base WOFF2 font references in shield.js: {len(font_files)}")
    total_font_bytes = 0
    for fn in font_files:
        fp = EXT_DIR / "fonts" / fn
        assert_ok(fp.exists() and fp.stat().st_size > 10000, f"font exists: fonts/{fn} ({fp.stat().st_size // 1024} KB)")
        total_font_bytes += fp.stat().st_size
    assert_ok(total_font_bytes < 1024 * 1024, f"total bundled fonts < 1 MB ({total_font_bytes / 1024:.1f} KB)")

    # 4. Popup CSP compliance (no inline <script> or on* handlers)
    popup_html = (EXT_DIR / "popup" / "popup.html").read_text(encoding="utf-8")
    parser = InlineCheckParser()
    parser.feed(popup_html)
    assert_ok(len(parser.inline_scripts) == 0, "popup.html has 0 inline <script> tags")
    assert_ok(len(parser.inline_handlers) == 0, "popup.html has 0 inline on* event handlers")

    # 5. JS syntax check + async/await hygiene (no .then chains)
    js_files = [
        EXT_DIR / "background" / "service-worker.js",
        EXT_DIR / "content" / "shield.js",
        EXT_DIR / "popup" / "popup.js",
    ]
    for jf in js_files:
        subprocess.check_call(["node", "--check", str(jf)])
        src = jf.read_text(encoding="utf-8")
        assert_ok(".then(" not in src, f"{jf.name}: syntax OK and 0 .then() chains")

    # 6. Packaged CWS ZIP validation
    zip_path = ZIP_DIR / f"lexrail-screenshield-v{manifest['version']}.zip"
    assert_ok(zip_path.exists(), f"packaged ZIP exists: {zip_path.name}")
    zip_kb = zip_path.stat().st_size / 1024
    assert_ok(zip_kb < 1536, f"packaged ZIP < 1.5 MB ({zip_kb:.1f} KB)")
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
        assert_ok("manifest.json" in names, "ZIP contains manifest.json")
        assert_ok("background/service-worker.js" in names, "ZIP contains background/service-worker.js")
        assert_ok("content/shield.js" in names, "ZIP contains content/shield.js")
        assert_ok("popup/popup.html" in names, "ZIP contains popup/popup.html")
        assert_ok(all(f"fonts/{fn}" in names for fn in font_files), "ZIP contains all 9 fonts")
        assert_ok(all(icons[s] in names for s in icons), "ZIP contains all 4 icons")
        for forbidden in ("build.py", "test_extension.py", "CHROMEWEBSTORE.md", "PRIVACY.md"):
            assert_ok(forbidden not in names, f"ZIP excludes {forbidden}")

    # 7. CHROMEWEBSTORE.md & PRIVACY.md alignment
    cws_text = (EXT_DIR / "CHROMEWEBSTORE.md").read_text(encoding="utf-8")
    assert_ok(manifest["name"] in cws_text, "CHROMEWEBSTORE.md matches manifest name")
    assert_ok(desc in cws_text, "CHROMEWEBSTORE.md matches manifest short description")
    for p_name in list(perms) + ["optional_host_permissions"]:
        assert_ok(f"`{p_name}`" in cws_text or p_name in cws_text, f"CHROMEWEBSTORE.md justifies {p_name}")
    assert_ok((EXT_DIR / "PRIVACY.md").exists(), "PRIVACY.md exists")

    # 8. Critical MV3 synchronous user-gesture check in popup.js
    popup_js = (EXT_DIR / "popup" / "popup.js").read_text(encoding="utf-8")
    m_auto = re.search(r'autoProtectChk\.addEventListener\("change",\s*\(\)\s*=>\s*\{(.*?)\n\s*\}\);', popup_js, re.S)
    assert_ok(m_auto is not None, "autoProtectChk change handler found")
    handler_body = m_auto.group(1)
    idx_req = handler_body.find("chrome.permissions.request")
    idx_await = handler_body.find("await ")
    assert_ok(idx_req != -1 and (idx_await == -1 or idx_req < idx_await), "chrome.permissions.request() called before any await in handler")

    print(f"\nALL STATIC CHECKS PASSED for {manifest['name']} v{manifest['version']}!")


if __name__ == "__main__":
    main()
