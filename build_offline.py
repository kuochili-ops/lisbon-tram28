#!/usr/bin/env python3
"""Package C:\\AI\\lisbon_tram28\\index.html + assets\\ into a single self-contained
offline HTML file (lisbon_tram28_offline.html) that runs directly via file://
with zero external network requests and zero changes to original source files.

Usage:
    C:\\AI\\ComfyUI_windows_portable\\python_embeded\\python.exe build_offline.py
"""
from __future__ import annotations

import base64
import io
import json
import re
import sys
import tempfile
import urllib.request
from pathlib import Path
from PIL import Image

PROJECT_DIR = Path(__file__).resolve().parent
SRC_HTML = PROJECT_DIR / "index.html"
OUT_HTML = PROJECT_DIR / "lisbon_tram28_offline.html"
WEBP_QUALITY = 85
WEBP_METHOD = 6
MAX_BYTES = 8 * 1024 * 1024


def fetch_cached(url: str, cache_path: Path) -> str:
    if cache_path.exists() and cache_path.stat().st_size > 0:
        return cache_path.read_text(encoding="utf-8")
    req = urllib.request.Request(url, headers={"User-Agent": "lisbon-tram28-offline-builder/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read().decode("utf-8")
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(data, encoding="utf-8")
    return data


def convert_three_to_iife(three_src: str, version: str, license_text: str) -> str:
    # Ensure no unexpected ESM imports remain
    if re.search(r"^\s*import\s", three_src, re.MULTILINE):
        raise RuntimeError("three.module.min.js contains unexpected import statements.")
    m = re.search(r"export\s*\{([^}]+)\}\s*;?\s*$", three_src)
    if not m:
        raise RuntimeError("Could not locate trailing export { ... } in three.module.min.js.")
    export_list = m.group(1)
    props = []
    for raw_item in export_list.split(","):
        item = raw_item.strip()
        if not item:
            continue
        if " as " in item:
            local_name, exported_name = [p.strip() for p in item.split(" as ", 1)]
            props.append(f"{exported_name}:{local_name}")
        else:
            props.append(f"{item}:{item}")
    body = three_src[: m.start()].rstrip()
    # Clean license banner comment
    lic_lines = "\n".join(f" * {line}".rstrip() for line in license_text.strip().splitlines())
    banner = (
        f"/*\n"
        f" * Three.js v{version} & OrbitControls (bundled for offline use)\n"
        f" *\n"
        f"{lic_lines}\n"
        f" */"
    )
    return (
        f"{banner}\n"
        f"const THREE = (function () {{\n"
        f'  "use strict";\n'
        f"{body}\n"
        f"  return {{{','.join(props)}}};\n"
        f"}})();"
    )


def convert_orbit_to_iife(orbit_src: str) -> str:
    imp_pat = re.compile(r"import\s*\{([^}]+)\}\s*from\s*['\"]three['\"]\s*;?")
    imp_m = imp_pat.search(orbit_src)
    if not imp_m:
        raise RuntimeError("Could not locate import { ... } from 'three'; in OrbitControls.js.")
    converted = imp_pat.sub(lambda mm: f"const {{{mm.group(1)}}} = THREE;", orbit_src, count=1)

    exp_pat = re.compile(r"export\s*\{\s*OrbitControls\s*\}\s*;?")
    if not exp_pat.search(converted):
        raise RuntimeError("Could not locate export { OrbitControls }; in OrbitControls.js.")
    converted = exp_pat.sub("return OrbitControls;", converted, count=1)

    if re.search(r"^\s*(?:import|export)\s", converted, re.MULTILINE):
        raise RuntimeError("OrbitControls.js still has unresolved import/export statements.")

    return (
        "const OrbitControls = (function (THREE) {\n"
        '  "use strict";\n'
        f"{converted}\n"
        "})(THREE);"
    )


def encode_textures(app_script: str) -> tuple[dict[str, str], list[dict]]:
    refs = sorted(set(re.findall(r"""['"](\./assets/[^'"]+)['"]""", app_script)))
    if not refs:
        raise RuntimeError("No ./assets/ texture references found in app script.")
    data_map: dict[str, str] = {}
    stats: list[dict] = []
    for rel in refs:
        fpath = (PROJECT_DIR / rel.lstrip("./")).resolve()
        if not fpath.exists():
            raise FileNotFoundError(f"Referenced texture not found: {fpath}")
        png_bytes = fpath.stat().st_size
        with Image.open(fpath) as im:
            rgb = im.convert("RGB")
            buf = io.BytesIO()
            rgb.save(buf, format="WEBP", quality=WEBP_QUALITY, method=WEBP_METHOD)
            webp_bytes = buf.getvalue()
        b64 = base64.b64encode(webp_bytes).decode("ascii")
        uri = f"data:image/webp;base64,{b64}"
        data_map[rel] = uri
        stats.append({
            "rel": rel,
            "name": fpath.name,
            "png_bytes": png_bytes,
            "webp_bytes": len(webp_bytes),
            "uri_bytes": len(uri.encode("utf-8")),
        })
    return data_map, stats


def main() -> None:
    if not SRC_HTML.exists():
        raise FileNotFoundError(f"Source HTML missing: {SRC_HTML}")
    html = SRC_HTML.read_text(encoding="utf-8")

    # Extract exact Three.js version from importmap CDN URL
    ver_m = re.search(r"cdn\.jsdelivr\.net/npm/three@(\d+\.\d+\.\d+)/", html)
    if not ver_m:
        raise RuntimeError("Could not detect Three.js version from importmap in index.html.")
    three_version = ver_m.group(1)

    cache_dir = Path(tempfile.gettempdir()) / f"lisbon_tram28_three_{three_version}"
    three_url = f"https://cdn.jsdelivr.net/npm/three@{three_version}/build/three.module.min.js"
    orbit_url = f"https://cdn.jsdelivr.net/npm/three@{three_version}/examples/jsm/controls/OrbitControls.js"
    lic_url = f"https://cdn.jsdelivr.net/npm/three@{three_version}/LICENSE"

    print(f"Fetching/caching Three.js v{three_version} in {cache_dir} ...")
    three_src = fetch_cached(three_url, cache_dir / "three.module.min.js")
    orbit_src = fetch_cached(orbit_url, cache_dir / "OrbitControls.js")
    license_text = fetch_cached(lic_url, cache_dir / "LICENSE")

    three_iife = convert_three_to_iife(three_src, three_version, license_text)
    orbit_iife = convert_orbit_to_iife(orbit_src)

    # Extract app module script
    mod_pat = re.compile(r'<script\s+type="module">(.*?)</script>', re.DOTALL)
    mod_m = mod_pat.search(html)
    if not mod_m:
        raise RuntimeError('Could not locate <script type="module"> block in index.html.')
    app_src = mod_m.group(1)

    # Encode all referenced textures to WebP q85 base64 data URIs
    assets_map, tex_stats = encode_textures(app_src)

    # Strip ESM imports from app script
    app_clean = re.sub(r"^\s*import\s+\*\s+as\s+THREE\s+from\s+['\"]three['\"]\s*;?\s*$", "", app_src, flags=re.MULTILINE)
    app_clean = re.sub(r"^\s*import\s+\{\s*OrbitControls\s*\}\s+from\s+['\"]three/addons/controls/OrbitControls\.js['\"]\s*;?\s*$", "", app_clean, flags=re.MULTILINE)

    # Patch loadTex(url) to resolve embedded data URI without changing any ./assets/... call sites or repeat values
    load_pat = re.compile(r"(function\s+loadTex\s*\(\s*url\s*\)\s*\{\s*return\s+new\s+Promise\s*\([^)]*\)\s*=>\s*\{\s*)(loader\.load\(\s*url,)")
    if not load_pat.search(app_clean):
        raise RuntimeError("Could not locate loader.load(url, ...) inside loadTex(url).")
    app_clean = load_pat.sub(r"\1const resolvedUrl = __OFFLINE_ASSETS[url] || url;\n        loader.load(resolvedUrl,", app_clean, count=1)

    assets_js = "const __OFFLINE_ASSETS = " + json.dumps(assets_map, separators=(",", ":")) + ";"

    combined_js = (
        f"{three_iife}\n\n"
        f"{orbit_iife}\n\n"
        "(function () {\n"
        '  "use strict";\n'
        f"  {assets_js}\n"
        f"{app_clean}\n"
        "})();"
    )
    # Prevent accidental script tag termination inside inline JS
    combined_js = re.sub(r"</script", r"<\\/script", combined_js, flags=re.IGNORECASE)

    # Strip importmap block & replace module script with classic self-contained <script>
    out_html = re.sub(r'\s*<script\s+type="importmap">.*?</script>', "", html, flags=re.DOTALL)
    out_html = mod_pat.sub(lambda _: f"<script>\n{combined_js}\n  </script>", out_html, count=1)

    # Sanity verification: zero external https:// URLs, and only standard W3C XML namespaces allowed
    allowed_ns = {"http://www.w3.org/2000/svg", "http://www.w3.org/1999/xhtml"}
    https_hits = re.findall(r"https://[^\s\"'<>]+", out_html)
    http_hits = [u for u in re.findall(r"http://[^\s\"'<>]+", out_html) if u not in allowed_ns]
    if https_hits:
        raise RuntimeError(f"Unexpected https:// URLs remain in offline HTML: {https_hits[:5]}")
    if http_hits:
        raise RuntimeError(f"Unexpected http:// URLs remain in offline HTML: {http_hits[:5]}")
    if "importmap" in out_html.lower():
        raise RuntimeError("importmap still present in offline HTML!")

    OUT_HTML.write_text(out_html, encoding="utf-8")
    total_bytes = OUT_HTML.stat().st_size
    three_bytes = len(three_iife.encode("utf-8"))
    orbit_bytes = len(orbit_iife.encode("utf-8"))
    app_bytes = len(app_clean.encode("utf-8"))
    tex_total_uri = sum(t["uri_bytes"] for t in tex_stats)

    print(f"\n=== BUILD SUCCESS: {OUT_HTML} ===")
    print(f"Three.js version: v{three_version} (MIT license embedded)")
    print(f"Total file size : {total_bytes:,} bytes ({total_bytes / (1024 * 1024):.3f} MB)")
    print(f"  - Three.js    : {three_bytes:,} bytes ({three_bytes / total_bytes * 100:.1f}%)")
    print(f"  - OrbitCtrl   : {orbit_bytes:,} bytes ({orbit_bytes / total_bytes * 100:.1f}%)")
    print(f"  - App + HTML  : {total_bytes - three_bytes - orbit_bytes - tex_total_uri:,} bytes (app JS ~{app_bytes:,} bytes)")
    print(f"  - Textures (WebP q{WEBP_QUALITY} base64):")
    for t in tex_stats:
        print(
            f"      {t['name']:24s} PNG={t['png_bytes']/1024:7.1f} KB -> "
            f"WebP={t['webp_bytes']/1024:6.1f} KB -> b64 URI={t['uri_bytes']/1024:6.1f} KB "
            f"({t['uri_bytes'] / total_bytes * 100:.1f}%)"
        )
    if total_bytes > MAX_BYTES:
        print(f"WARNING: File exceeds 8 MB target ({total_bytes / (1024 * 1024):.3f} MB)!")
        sys.exit(2)
    else:
        print(f"Size check: PASS ({total_bytes / (1024 * 1024):.3f} MB <= 8.000 MB)")


if __name__ == "__main__":
    main()
