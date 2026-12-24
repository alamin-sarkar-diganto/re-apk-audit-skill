#!/usr/bin/env python3
"""Phase 1 one-command APK inspection for the re-apk-audit skill.

Pure-stdlib: no aapt/apktool required. Parses the binary
AndroidManifest.xml (AXML) directly and inventories the APK zip.

Usage:
    python3 scripts/inspect_apk.py app.apk              # human report
    python3 scripts/inspect_apk.py app.apk --json       # machine-readable
    python3 scripts/inspect_apk.py app.apk --md > report.md

JSON schema: docs/json-schema.md
Exit codes: 0 ok, 2 not an APK / unreadable manifest.
"""
import argparse, hashlib, json, struct, sys, zipfile
from pathlib import Path

# ---------- binary AndroidManifest.xml (AXML) parser ----------
def _u16(b, o): return struct.unpack_from("<H", b, o)[0]
def _u32(b, o): return struct.unpack_from("<I", b, o)[0]

def _string_pool(data, off):
    """Return list of strings from a ResStringPool chunk at off."""
    header_size = _u16(data, off + 2)
    count = _u32(data, off + 8)
    flags = _u32(data, off + 16)
    strings_start = _u32(data, off + 20)
    utf8 = bool(flags & (1 << 8))
    offsets = [_u32(data, off + header_size + 4 * i) for i in range(count)]
    base = off + strings_start
    out = []
    for o in offsets:
        p = base + o
        try:
            if utf8:
                # two length fields (utf16 len, utf8 len), each 1-2 bytes
                for _ in range(2):
                    n = data[p]; p += 1
                    if n & 0x80:
                        n = ((n & 0x7F) << 8) | data[p]; p += 1
                out.append(data[p:p + n].decode("utf-8", "replace"))
            else:
                n = _u16(data, p); p += 2
                if n & 0x8000:
                    n = ((n & 0x7FFF) << 16) | _u16(data, p); p += 2
                out.append(data[p:p + 2 * n].decode("utf-16-le", "replace"))
        except Exception:
            out.append("")
    return out

def parse_axml(data):
    """Return list of (element_name, {attr_name: value}, depth)."""
    if len(data) < 8 or _u16(data, 0) != 0x0003:
        raise ValueError("not a binary AndroidManifest.xml")
    strings, elements, depth = [], [], 0
    off = _u16(data, 2)  # file header size
    while off + 8 <= len(data):
        ctype, header_size, size = _u16(data, off), _u16(data, off + 2), _u32(data, off + 4)
        if size < 8:
            break
        if ctype == 0x0001:  # string pool
            strings = _string_pool(data, off)
        elif ctype == 0x0102:  # start element
            name_idx = _u32(data, off + 20)
            attr_start = _u16(data, off + 24)
            attr_size = _u16(data, off + 26)
            attr_count = _u16(data, off + 28)
            attrs = {}
            for i in range(attr_count):
                a = off + 16 + attr_start + i * attr_size
                a_name = _u32(data, a + 4)
                raw = _u32(data, a + 8)
                v_type, v_data = data[a + 15], _u32(data, a + 16)
                key = strings[a_name] if a_name < len(strings) else str(a_name)
                if raw != 0xFFFFFFFF and raw < len(strings):
                    val = strings[raw]
                elif v_type == 0x03 and v_data < len(strings):      # string
                    val = strings[v_data]
                elif v_type == 0x12:                                  # boolean
                    val = bool(v_data)
                elif v_type in (0x10, 0x11):                          # int / hex
                    val = v_data if v_data < 0x80000000 else v_data - 0x100000000
                elif v_type == 0x01:                                  # reference
                    val = f"@0x{v_data:08x}"
                else:
                    val = v_data
                attrs[key] = val
            el = strings[name_idx] if name_idx < len(strings) else str(name_idx)
            elements.append((el, attrs, depth))
            depth += 1
        elif ctype == 0x0103:  # end element
            depth = max(0, depth - 1)
        off += size
    return elements

# ---------- inspection ----------
def inspect(path):
    p = Path(path)
    raw = p.read_bytes()
    report = {
        "file": p.name,
        "size_bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "package": None, "version_code": None, "version_name": None,
        "min_sdk": None, "target_sdk": None, "max_sdk": None,
        "permissions": [], "features": [],
        "components": {"activity": [], "activity-alias": [], "service": [],
                       "receiver": [], "provider": []},
        "native_libs": {}, "dex_files": [], "signing": {},
        "resources_arsc": None, "entry_count": 0,
    }
    with zipfile.ZipFile(p) as z:
        infos = z.infolist()
        report["entry_count"] = len(infos)
        names = [i.filename for i in infos]
        for i in infos:
            if i.filename.startswith("lib/") and i.filename.endswith(".so"):
                abi = i.filename.split("/")[1]
                report["native_libs"].setdefault(abi, []).append(
                    {"name": i.filename.split("/")[-1], "size_bytes": i.file_size})
            elif i.filename.endswith(".dex"):
                report["dex_files"].append(
                    {"name": i.filename, "size_bytes": i.file_size})
            elif i.filename == "resources.arsc":
                report["resources_arsc"] = {
                    "size_bytes": i.file_size,
                    "stored_uncompressed": i.compress_type == zipfile.ZIP_STORED}
        report["signing"] = {
            "v1_jar_entries": [n for n in names
                               if n.startswith("META-INF/")
                               and n.rsplit(".", 1)[-1].upper() in ("RSA", "DSA", "EC", "SF")],
            "v2_v3_block_note": "APK Signing Block (v2/v3) is not in the zip "
                                "listing; verify with apksigner if available.",
        }
        if "AndroidManifest.xml" not in names:
            raise ValueError("AndroidManifest.xml missing — not an APK?")
        elements = parse_axml(z.read("AndroidManifest.xml"))

    current = None  # component awaiting possible <intent-filter> child
    for el, attrs, depth in elements:
        if el == "manifest":
            report["package"] = attrs.get("package")
            report["version_code"] = attrs.get("versionCode")
            report["version_name"] = attrs.get("versionName")
        elif el == "uses-sdk":
            report["min_sdk"] = attrs.get("minSdkVersion")
            report["target_sdk"] = attrs.get("targetSdkVersion")
            report["max_sdk"] = attrs.get("maxSdkVersion")
        elif el in ("uses-permission", "uses-permission-sdk-23"):
            if attrs.get("name"):
                report["permissions"].append(attrs["name"])
        elif el == "uses-feature":
            report["features"].append(
                {"name": attrs.get("name"), "required": attrs.get("required", True)})
        elif el in report["components"]:
            comp = {"name": attrs.get("name"),
                    "exported": attrs.get("exported"),
                    "has_intent_filter": False}
            report["components"][el].append(comp)
            current = comp
        elif el == "intent-filter" and current is not None:
            current["has_intent_filter"] = True
    # exported resolution: explicit attr wins; else intent-filter => exported
    # (pre-Android-12 default; Android 12+ requires the explicit attribute)
    for comps in report["components"].values():
        for c in comps:
            if c["exported"] is None:
                c["exported"] = c["has_intent_filter"]
                c["exported_source"] = "inferred-from-intent-filter"
            else:
                c["exported_source"] = "explicit"
    report["permissions"] = sorted(set(report["permissions"]))
    report["exported_components"] = [
        {"type": t, "name": c["name"]}
        for t, comps in report["components"].items() for c in comps if c["exported"]]
    return report

def render_text(r):
    mb = r["size_bytes"] / 1e6
    lines = [f"APK inspection: {r['file']} ({mb:.2f} MB, {r['entry_count']} entries)",
             f"  sha256        {r['sha256']}",
             f"  package       {r['package']}",
             f"  version       {r['version_name']} (code {r['version_code']})",
             f"  sdk           min {r['min_sdk']} · target {r['target_sdk']}"
             + (f" · max {r['max_sdk']}" if r["max_sdk"] else ""),
             f"  dex files     {len(r['dex_files'])}"
             + "".join(f"\n                  {d['name']} ({d['size_bytes']/1e6:.2f} MB)"
                       for d in r["dex_files"]),
             f"  native ABIs   {', '.join(r['native_libs']) or 'none'}"
             + "".join(f"\n                  {abi}: {len(libs)} libs"
                       for abi, libs in r["native_libs"].items()),
             f"  resources.arsc {'stored (uncompressed)' if r['resources_arsc'] and r['resources_arsc']['stored_uncompressed'] else 'compressed/missing'}",
             f"  v1 signing    {', '.join(r['signing']['v1_jar_entries']) or 'none (v2/v3 block only?)'}",
             f"  permissions   {len(r['permissions'])}"]
    lines += [f"                  {p}" for p in r["permissions"]]
    for t, comps in r["components"].items():
        if comps:
            lines.append(f"  {t:<14}{len(comps)} ({sum(c['exported'] for c in comps)} exported)")
    lines.append(f"  exported total {len(r['exported_components'])}")
    lines += [f"                  [{c['type']}] {c['name']}"
              for c in r["exported_components"]]
    return "\n".join(lines)

def render_md(r):
    return ("# Phase 1 inspection — " + r["file"] + "\n\n```text\n"
            + render_text(r) + "\n```\n")

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("apk")
    ap.add_argument("--json", action="store_true", help="machine-readable JSON")
    ap.add_argument("--md", action="store_true", help="Markdown report")
    a = ap.parse_args()
    try:
        r = inspect(a.apk)
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(r, indent=2) if a.json
          else render_md(r) if a.md else render_text(r))
    return 0

if __name__ == "__main__":
    sys.exit(main())
