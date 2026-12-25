#!/usr/bin/env python3
"""Phase 1 one-command APK inspection for the re-apk-audit skill.

Pure-stdlib: no aapt/apktool required. Parses the binary
AndroidManifest.xml (AXML) directly and inventories the APK zip.

Usage:
    python3 scripts/inspect_apk.py app.apk              # human report
    python3 scripts/inspect_apk.py app.apk --json       # machine-readable
    python3 scripts/inspect_apk.py app.apk --md > report.md

Bounded processing (the APK is treated as untrusted input):
    --max-apk-size BYTES       default 1 GiB   (env INSPECT_APK_MAX_SIZE)
    --max-entries N            default 100000  (env INSPECT_APK_MAX_ENTRIES)
    --max-manifest-size BYTES  default 64 MiB  (env INSPECT_APK_MAX_MANIFEST_SIZE)
    --no-apksigner             never invoke apksigner even if present
                               (env INSPECT_APK_NO_APKSIGNER=1)

Signing is reported honestly: ``signing.verified`` is only ever true when
``apksigner verify`` was actually run and succeeded.  Presence of an APK
Signing Block (v2/v3/v3.1 IDs) is parsed from the file, but presence is
not verification.

JSON schema: docs/json-schema.md (``schema_version`` is emitted; fields are
additive within a version).  Exit codes: 0 ok, 2 not an APK / unreadable or
malformed manifest / a configured bound was exceeded.
"""
import argparse
import collections
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

SCHEMA_VERSION = 2

DEFAULT_MAX_APK_SIZE = 1 << 30          # 1 GiB
DEFAULT_MAX_ENTRIES = 100_000
DEFAULT_MAX_MANIFEST_SIZE = 64 << 20    # 64 MiB decompressed
MAX_SIGNING_BLOCK_SIZE = 64 << 20       # parse cap for the signing block
MAX_CERT_ENTRY_SIZE = 1 << 20           # scan cap for META-INF cert blobs
MAX_STRING_POOL_COUNT = 1_000_000
MAX_ELEMENTS = 500_000
MAX_ATTRS_PER_ELEMENT = 4096
_HASH_CHUNK = 1 << 20

# APK Signing Block ID-value pair IDs (see AOSP apksig).
_SIGNING_BLOCK_IDS = {
    0x7109871A: "v2",
    0xF05368C0: "v3",
    0x1B93AD61: "v3.1",
    0x42726577: "v4",
    0x2B09189E: "source-stamp",
    0x504B4453: "dependency-info",
}
_SIGNING_BLOCK_MAGIC = b"APK Sig Block 42"
_DEX_RE = re.compile(r"^classes\d*\.dex$")
_LIB_RE = re.compile(r"^lib/([^/]+)/([^/]+\.so)$")


class InspectError(ValueError):
    """Predictable, user-facing inspection failure (exit code 2)."""


# ---------- binary AndroidManifest.xml (AXML) parser ----------
def _need(data, off, length, what):
    if off < 0 or length < 0 or off + length > len(data):
        raise InspectError(
            f"malformed AndroidManifest.xml: truncated {what} "
            f"(offset {off}, need {length} bytes, file is {len(data)} bytes)")


def _u16(b, o):
    _need(b, o, 2, "uint16 field")
    return struct.unpack_from("<H", b, o)[0]


def _u32(b, o):
    _need(b, o, 4, "uint32 field")
    return struct.unpack_from("<I", b, o)[0]


def _string_pool(data, chunk_off, chunk_size):
    """Return list of strings from a ResStringPool chunk, bounds-checked."""
    chunk_end = chunk_off + chunk_size
    header_size = _u16(data, chunk_off + 2)
    if header_size < 28 or header_size > chunk_size:
        raise InspectError("malformed AndroidManifest.xml: bad string-pool "
                           f"header size {header_size}")
    count = _u32(data, chunk_off + 8)
    style_count = _u32(data, chunk_off + 12)
    flags = _u32(data, chunk_off + 16)
    strings_start = _u32(data, chunk_off + 20)
    if count > MAX_STRING_POOL_COUNT:
        raise InspectError(f"malformed AndroidManifest.xml: string pool "
                           f"declares {count} strings (cap "
                           f"{MAX_STRING_POOL_COUNT})")
    # The offset tables (strings + styles) must fit inside the chunk.
    offsets_end = header_size + 4 * (count + style_count)
    if offsets_end > chunk_size:
        raise InspectError("malformed AndroidManifest.xml: string-pool "
                           "offset table overruns its chunk")
    if strings_start < offsets_end or strings_start > chunk_size:
        raise InspectError("malformed AndroidManifest.xml: string-pool "
                           f"strings_start {strings_start} outside chunk")
    utf8 = bool(flags & (1 << 8))
    base = chunk_off + strings_start
    out = []
    for i in range(count):
        rel = _u32(data, chunk_off + header_size + 4 * i)
        p = base + rel
        if p < base or p >= chunk_end:
            raise InspectError("malformed AndroidManifest.xml: string "
                               f"offset {rel} outside string pool")
        if utf8:
            # two length fields (utf16 len, utf8 len), each 1-2 bytes
            n = 0
            for _ in range(2):
                _need(data, p, 1, "utf8 string length")
                n = data[p]
                p += 1
                if n & 0x80:
                    _need(data, p, 1, "utf8 string length")
                    n = ((n & 0x7F) << 8) | data[p]
                    p += 1
            if p + n > chunk_end:
                raise InspectError("malformed AndroidManifest.xml: utf8 "
                                   "string overruns string pool")
            out.append(data[p:p + n].decode("utf-8", "replace"))
        else:
            n = _u16(data, p)
            p += 2
            if n & 0x8000:
                n = ((n & 0x7FFF) << 16) | _u16(data, p)
                p += 2
            if p + 2 * n > chunk_end:
                raise InspectError("malformed AndroidManifest.xml: utf16 "
                                   "string overruns string pool")
            out.append(data[p:p + 2 * n].decode("utf-16-le", "replace"))
    return out


def _string_at(strings, idx, what):
    if idx >= len(strings):
        raise InspectError(f"malformed AndroidManifest.xml: {what} string "
                           f"index {idx} out of range ({len(strings)} strings)")
    return strings[idx]


def _parse_axml_events(data):
    """Return [(kind, name, attrs, depth)]; kind is 'start' or 'end'."""
    if len(data) < 8:
        raise InspectError("malformed AndroidManifest.xml: too short "
                           f"({len(data)} bytes)")
    if _u16(data, 0) != 0x0003:
        raise InspectError("not a binary AndroidManifest.xml")
    header_size = _u16(data, 2)
    total_size = _u32(data, 4)
    if header_size < 8 or header_size > len(data):
        raise InspectError("malformed AndroidManifest.xml: bad file "
                           f"header size {header_size}")
    if total_size < header_size or total_size > len(data):
        raise InspectError("malformed AndroidManifest.xml: declared size "
                           f"{total_size} exceeds available {len(data)} bytes "
                           "(truncated?)")
    strings, events, depth = [], [], 0
    saw_string_pool = False
    off = header_size
    while off < total_size:
        _need(data, off, 8, "chunk header")
        ctype = _u16(data, off)
        chunk_header = _u16(data, off + 2)
        size = _u32(data, off + 4)
        if size < 8 or chunk_header < 8 or chunk_header > size:
            raise InspectError("malformed AndroidManifest.xml: bad chunk "
                               f"at offset {off} (type 0x{ctype:04x}, "
                               f"header {chunk_header}, size {size})")
        if off + size > total_size:
            raise InspectError("malformed AndroidManifest.xml: chunk at "
                               f"offset {off} overruns file (truncated?)")
        if ctype == 0x0001:  # string pool
            strings = _string_pool(data, off, size)
            saw_string_pool = True
        elif ctype == 0x0102:  # start element
            if not saw_string_pool:
                raise InspectError("malformed AndroidManifest.xml: element "
                                   "before any string pool")
            if size < 36:
                raise InspectError("malformed AndroidManifest.xml: "
                                   "start-element chunk too small")
            name_idx = _u32(data, off + 20)
            attr_start = _u16(data, off + 24)
            attr_size = _u16(data, off + 26)
            attr_count = _u16(data, off + 28)
            if attr_count > MAX_ATTRS_PER_ELEMENT:
                raise InspectError("malformed AndroidManifest.xml: element "
                                   f"declares {attr_count} attributes (cap "
                                   f"{MAX_ATTRS_PER_ELEMENT})")
            if attr_count and attr_size < 20:
                raise InspectError("malformed AndroidManifest.xml: "
                                   f"attribute size {attr_size} too small")
            attrs_begin = 16 + attr_start
            if attrs_begin + attr_count * attr_size > size:
                raise InspectError("malformed AndroidManifest.xml: "
                                   "attributes overrun start-element chunk")
            attrs = {}
            for i in range(attr_count):
                a = off + attrs_begin + i * attr_size
                a_name = _u32(data, a + 4)
                raw = _u32(data, a + 8)
                v_type, v_data = data[a + 15], _u32(data, a + 16)
                key = _string_at(strings, a_name, "attribute name")
                if raw != 0xFFFFFFFF:
                    val = _string_at(strings, raw, "attribute raw value")
                elif v_type == 0x03:                          # string
                    val = _string_at(strings, v_data, "attribute value")
                elif v_type == 0x12:                          # boolean
                    val = bool(v_data)
                elif v_type in (0x10, 0x11):                  # int / hex
                    val = v_data if v_data < 0x80000000 else v_data - 0x100000000
                elif v_type == 0x01:                          # reference
                    val = f"@0x{v_data:08x}"
                else:
                    val = v_data
                attrs[key] = val
            el = _string_at(strings, name_idx, "element name")
            events.append(("start", el, attrs, depth))
            depth += 1
            if len(events) > MAX_ELEMENTS:
                raise InspectError("malformed AndroidManifest.xml: too "
                                   f"many elements (cap {MAX_ELEMENTS})")
        elif ctype == 0x0103:  # end element
            if size < 24:
                raise InspectError("malformed AndroidManifest.xml: "
                                   "end-element chunk too small")
            if depth == 0:
                raise InspectError("malformed AndroidManifest.xml: "
                                   "end element without matching start")
            depth -= 1
            name_idx = _u32(data, off + 20)
            el = _string_at(strings, name_idx, "element name")
            events.append(("end", el, {}, depth))
        # other chunk types (resource map, namespaces, cdata) are skipped,
        # but were bounds-checked above like every chunk.
        off += size
    if depth != 0:
        raise InspectError("malformed AndroidManifest.xml: truncated, "
                           f"{depth} element(s) never closed")
    if not events:
        raise InspectError("malformed AndroidManifest.xml: no elements")
    return events


def parse_axml(data):
    """Return list of (element_name, {attr_name: value}, depth)."""
    return [(name, attrs, depth)
            for kind, name, attrs, depth in _parse_axml_events(data)
            if kind == "start"]


# ---------- bounded file / zip helpers ----------
def _env_int(name, default):
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        value = int(raw, 10)
    except ValueError:
        raise InspectError(f"invalid {name}={raw!r}: expected an integer")
    if value <= 0:
        raise InspectError(f"invalid {name}={raw!r}: must be positive")
    return value


def _resolve_limit(value, env_name, default, flag):
    if value is None:
        return _env_int(env_name, default)
    if value <= 0:
        raise InspectError(f"{flag} must be positive (got {value})")
    return value


def _stream_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(_HASH_CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def _eocd(path, file_size):
    """Locate the End Of Central Directory record.

    Returns (cd_offset, cd_size, entry_count_hint) or None.  Entry count is
    None for ZIP64 (0xFFFF sentinel).  Only the file tail is read.
    """
    if file_size < 22:
        return None
    tail_len = min(file_size, 22 + 0xFFFF)
    with open(path, "rb") as fh:
        fh.seek(file_size - tail_len)
        tail = fh.read(tail_len)
    pos = tail.rfind(b"PK\x05\x06")
    while pos != -1:
        if pos + 22 <= len(tail):
            comment_len = struct.unpack_from("<H", tail, pos + 20)[0]
            if pos + 22 + comment_len == len(tail):
                cd_size, cd_offset = struct.unpack_from("<II", tail, pos + 12)
                entries = struct.unpack_from("<H", tail, pos + 10)[0]
                return (cd_offset, cd_size,
                        None if entries == 0xFFFF else entries)
        pos = tail.rfind(b"PK\x05\x06", 0, pos)
    return None


def _parse_signing_block(path, file_size, warnings):
    """Parse APK Signing Block presence / scheme IDs.  Never verifies."""
    info = {"signing_block_present": False, "schemes_present": [],
            "signing_block_ids": [], "debug_cert_suspected": False}
    eocd = _eocd(path, file_size)
    if eocd is None:
        return info
    cd_offset = eocd[0]
    if cd_offset == 0xFFFFFFFF:
        warnings.append("ZIP64 central directory: APK Signing Block not "
                        "parsed; use apksigner to verify signing")
        return info
    if cd_offset < 24 or cd_offset > file_size:
        return info
    with open(path, "rb") as fh:
        fh.seek(cd_offset - 24)
        footer = fh.read(24)
        if len(footer) != 24 or footer[8:] != _SIGNING_BLOCK_MAGIC:
            return info
        info["signing_block_present"] = True
        size_field = struct.unpack_from("<Q", footer, 0)[0]
        block_total = size_field + 8
        if block_total < 32 or block_total > cd_offset:
            warnings.append("APK Signing Block present but its declared "
                            f"size ({block_total} bytes) is invalid; "
                            "schemes not parsed")
            return info
        if block_total > MAX_SIGNING_BLOCK_SIZE:
            warnings.append(f"APK Signing Block is {block_total} bytes "
                            f"(parse cap {MAX_SIGNING_BLOCK_SIZE}); "
                            "schemes not parsed")
            return info
        fh.seek(cd_offset - block_total)
        block = fh.read(block_total)
    if len(block) != block_total or \
            struct.unpack_from("<Q", block, 0)[0] != size_field:
        warnings.append("APK Signing Block size fields disagree; "
                        "schemes not parsed")
        return info
    if b"Android Debug" in block:
        info["debug_cert_suspected"] = True
    pos, end = 8, block_total - 24
    while pos < end:
        if pos + 8 > end:
            warnings.append("APK Signing Block has a truncated ID-value pair")
            break
        pair_len = struct.unpack_from("<Q", block, pos)[0]
        if pair_len < 4 or pos + 8 + pair_len > end:
            warnings.append("APK Signing Block ID-value pair overruns "
                            "the block; remaining pairs not parsed")
            break
        pair_id = struct.unpack_from("<I", block, pos + 8)[0]
        info["signing_block_ids"].append(f"0x{pair_id:08x}")
        scheme = _SIGNING_BLOCK_IDS.get(pair_id)
        if scheme and scheme not in info["schemes_present"]:
            info["schemes_present"].append(scheme)
        pos += 8 + pair_len
    return info


def _run_apksigner(path):
    """Run apksigner verify if available.  Returns dict or None."""
    exe = shutil.which("apksigner")
    if not exe:
        return None
    try:
        proc = subprocess.run(
            [exe, "verify", "--verbose", "--print-certs", str(path)],
            capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"verified": False, "error": f"apksigner failed to run: {e}"}
    out = (proc.stdout or "") + (proc.stderr or "")
    schemes = re.findall(r"Verified using v([\d.]+) scheme[^:]*:\s*true", out)
    result = {"verified": proc.returncode == 0,
              "schemes_verified": [f"v{s}" for s in schemes],
              "debug_cert": "Android Debug" in out}
    if proc.returncode != 0:
        result["error"] = out.strip()[:500] or \
            f"apksigner exited {proc.returncode}"
    return result


def _read_manifest(z, info, max_manifest_size, warnings):
    # Pre-check the declared decompressed size BEFORE reading anything:
    # this is the zip-bomb guard.
    if info.file_size > max_manifest_size:
        raise InspectError(
            f"AndroidManifest.xml decompressed size {info.file_size} bytes "
            f"exceeds cap {max_manifest_size} bytes (possible zip bomb); "
            "raise --max-manifest-size if this APK is trusted")
    if info.file_size > (10 << 20) and info.compress_size > 0 and \
            info.file_size / info.compress_size > 100:
        warnings.append("AndroidManifest.xml has an extreme compression "
                        f"ratio ({info.file_size // max(info.compress_size, 1)}x)")
    chunks, total = [], 0
    with z.open(info) as fh:
        while True:
            chunk = fh.read(_HASH_CHUNK)
            if not chunk:
                break
            total += len(chunk)
            if total > max_manifest_size:  # declared size lied; stop anyway
                raise InspectError(
                    "AndroidManifest.xml decompressed past cap "
                    f"{max_manifest_size} bytes while reading")
            chunks.append(chunk)
    return b"".join(chunks)


# ---------- inspection ----------
def inspect(path, max_apk_size=None, max_entries=None,
            max_manifest_size=None, use_apksigner=True):
    max_apk_size = _resolve_limit(max_apk_size, "INSPECT_APK_MAX_SIZE",
                                  DEFAULT_MAX_APK_SIZE, "--max-apk-size")
    max_entries = _resolve_limit(max_entries, "INSPECT_APK_MAX_ENTRIES",
                                 DEFAULT_MAX_ENTRIES, "--max-entries")
    max_manifest_size = _resolve_limit(
        max_manifest_size, "INSPECT_APK_MAX_MANIFEST_SIZE",
        DEFAULT_MAX_MANIFEST_SIZE, "--max-manifest-size")
    p = Path(path)
    if not p.is_file():
        raise InspectError(f"not a file: {path}")
    size_bytes = p.stat().st_size
    if size_bytes == 0:
        raise InspectError(f"empty file: {path}")
    if size_bytes > max_apk_size:
        raise InspectError(f"APK size {size_bytes} bytes exceeds cap "
                           f"{max_apk_size} bytes; raise --max-apk-size "
                           "if this APK is trusted")
    # Reject absurd entry counts from the EOCD before zipfile materialises
    # the whole central directory.
    eocd = _eocd(p, size_bytes)
    if eocd is not None and eocd[2] is not None and eocd[2] > max_entries:
        raise InspectError(f"ZIP declares {eocd[2]} entries, exceeding cap "
                           f"{max_entries}; raise --max-entries if trusted")

    warnings = []
    report = {
        "schema_version": SCHEMA_VERSION,
        "file": p.name,
        "size_bytes": size_bytes,
        "sha256": _stream_sha256(p),
        "package": None, "version_code": None, "version_code_major": None,
        "version_code_full": None, "version_name": None,
        "compile_sdk": None, "compile_sdk_codename": None,
        "min_sdk": None, "target_sdk": None, "max_sdk": None,
        "permissions": [], "permission_details": [], "features": [],
        "components": {"activity": [], "activity-alias": [], "service": [],
                       "receiver": [], "provider": []},
        "native_libs": {}, "dex_files": [], "other_dex_files": [],
        "signing": {}, "resources_arsc": None, "entry_count": 0,
        "total_uncompressed_bytes": 0, "duplicate_entries": [],
        "warnings": warnings,
    }
    try:
        zf = zipfile.ZipFile(p)
    except zipfile.BadZipFile as e:
        raise InspectError(f"not a ZIP/APK file: {e}")
    with zf as z:
        infos = z.infolist()
        if len(infos) > max_entries:
            raise InspectError(f"ZIP has {len(infos)} entries, exceeding "
                               f"cap {max_entries}")
        report["entry_count"] = len(infos)
        report["total_uncompressed_bytes"] = sum(i.file_size for i in infos)
        counts = collections.Counter(i.filename for i in infos)
        duplicates = sorted(n for n, c in counts.items() if c > 1)
        report["duplicate_entries"] = duplicates
        for name in duplicates:
            warnings.append(f"duplicate ZIP entry: {name} "
                            f"({counts[name]} copies; first copy inspected "
                            "where applicable)")
        v1_entries = []
        debug_cert = False
        for i in infos:
            name = i.filename
            lib_match = _LIB_RE.match(name)
            if lib_match:
                abi, lib_name = lib_match.groups()
                report["native_libs"].setdefault(abi, []).append(
                    {"name": lib_name, "size_bytes": i.file_size})
            elif name.startswith("lib/") and name.endswith(".so"):
                warnings.append(f"native library outside lib/<abi>/<name>.so "
                                f"layout, ignored: {name}")
            elif _DEX_RE.match(name):
                report["dex_files"].append(
                    {"name": name, "size_bytes": i.file_size})
            elif name.endswith(".dex"):
                report["other_dex_files"].append(
                    {"name": name, "size_bytes": i.file_size})
            elif name == "resources.arsc":
                if report["resources_arsc"] is None:
                    report["resources_arsc"] = {
                        "size_bytes": i.file_size,
                        "stored_uncompressed":
                            i.compress_type == zipfile.ZIP_STORED}
            if name.startswith("META-INF/") and \
                    name.rsplit(".", 1)[-1].upper() in ("RSA", "DSA", "EC", "SF"):
                v1_entries.append(name)
                # Bounded scan for the well-known debug-cert subject.
                if name.rsplit(".", 1)[-1].upper() in ("RSA", "DSA", "EC") \
                        and i.file_size <= MAX_CERT_ENTRY_SIZE:
                    try:
                        with z.open(i) as fh:
                            if b"Android Debug" in fh.read(MAX_CERT_ENTRY_SIZE):
                                debug_cert = True
                    except Exception:
                        warnings.append(f"could not read signing entry {name}")
        manifest_infos = [i for i in infos
                          if i.filename == "AndroidManifest.xml"]
        if not manifest_infos:
            raise InspectError("AndroidManifest.xml missing — not an APK?")
        manifest_data = _read_manifest(z, manifest_infos[0],
                                       max_manifest_size, warnings)
    report["dex_files"].sort(key=lambda d: d["name"])
    for abi in report["native_libs"]:
        report["native_libs"][abi].sort(key=lambda d: d["name"])

    block = _parse_signing_block(p, size_bytes, warnings)
    debug_cert = debug_cert or block["debug_cert_suspected"]
    signing = {
        # Never claim verification we did not perform.
        "verified": False,
        "verified_by": None,
        "v1_jar_entries": sorted(set(v1_entries)),
        "signing_block_present": block["signing_block_present"],
        "schemes_present": block["schemes_present"],
        "signing_block_ids": block["signing_block_ids"],
        "debug_cert_suspected": debug_cert,
        "v2_v3_block_note": (
            "APK Signing Block presence/schemes are parsed, but presence "
            "is not verification; signing.verified is only true when "
            "apksigner verify was run and succeeded."),
    }
    if debug_cert:
        warnings.append("signing certificate looks like the Android debug "
                        "certificate (CN=Android Debug); a release build "
                        "must not ship with it")
    if use_apksigner and os.environ.get("INSPECT_APK_NO_APKSIGNER") != "1":
        result = _run_apksigner(p)
        if result is not None:
            signing["verified"] = bool(result["verified"])
            signing["verified_by"] = "apksigner" if result["verified"] else None
            signing["apksigner"] = result
            if result.get("debug_cert"):
                signing["debug_cert_suspected"] = True
    report["signing"] = signing

    events = _parse_axml_events(manifest_data)
    open_components = []  # stack of (depth, component dict)
    for kind, el, attrs, depth in events:
        if kind == "end":
            while open_components and open_components[-1][0] >= depth:
                open_components.pop()
            continue
        if el == "manifest":
            report["package"] = attrs.get("package")
            report["version_code"] = attrs.get("versionCode")
            report["version_code_major"] = attrs.get("versionCodeMajor")
            report["version_name"] = attrs.get("versionName")
            report["compile_sdk"] = attrs.get("compileSdkVersion")
            report["compile_sdk_codename"] = \
                attrs.get("compileSdkVersionCodename")
        elif el == "uses-sdk":
            report["min_sdk"] = attrs.get("minSdkVersion")
            report["target_sdk"] = attrs.get("targetSdkVersion")
            report["max_sdk"] = attrs.get("maxSdkVersion")
        elif el in ("uses-permission", "uses-permission-sdk-23"):
            if attrs.get("name"):
                report["permissions"].append(attrs["name"])
                report["permission_details"].append({
                    "name": attrs["name"],
                    "max_sdk_version": attrs.get("maxSdkVersion"),
                    "sdk23_only": el == "uses-permission-sdk-23",
                })
        elif el == "uses-feature":
            report["features"].append(
                {"name": attrs.get("name"),
                 "required": attrs.get("required", True)})
        elif el in report["components"]:
            comp = {"name": attrs.get("name"),
                    "exported": attrs.get("exported"),
                    "permission": attrs.get("permission"),
                    "has_intent_filter": False,
                    "exported_warning": None}
            if el == "provider":
                comp["authorities"] = attrs.get("authorities")
                comp["read_permission"] = attrs.get("readPermission")
                comp["write_permission"] = attrs.get("writePermission")
            if el == "activity-alias":
                comp["target_activity"] = attrs.get("targetActivity")
            report["components"][el].append(comp)
            open_components.append((depth, comp))
        elif el == "intent-filter" and open_components and \
                depth == open_components[-1][0] + 1:
            open_components[-1][1]["has_intent_filter"] = True

    if not report["package"]:
        raise InspectError("manifest has no package attribute — "
                           "malformed or not an APK manifest")
    vc, vcm = report["version_code"], report["version_code_major"]
    if isinstance(vc, int) and isinstance(vcm, int):
        report["version_code_full"] = (vcm << 32) | (vc & 0xFFFFFFFF)
    elif isinstance(vc, int):
        report["version_code_full"] = vc

    # Exported resolution.  Explicit attribute always wins.  Otherwise:
    #  * provider: default true only when targetSdk < 17, else false.
    #  * other components with an intent-filter: pre-Android-12 default
    #    was exported=true, but targetSdk >= 31 must declare it explicitly;
    #    a missing attribute there is an install error, so report null
    #    plus a warning instead of guessing.
    #  * no intent-filter: not exported.
    target = report["target_sdk"] if isinstance(report["target_sdk"], int) \
        else None
    for ctype, comps in report["components"].items():
        for c in comps:
            if c["exported"] is not None:
                c["exported_source"] = "explicit"
            elif ctype == "provider":
                if target is None:
                    c["exported"] = None
                    c["exported_source"] = "unknown-target-sdk"
                    c["exported_warning"] = (
                        "provider has no android:exported and targetSdk "
                        "is unknown; default depends on targetSdk "
                        "(true if < 17, else false)")
                else:
                    c["exported"] = target < 17
                    c["exported_source"] = "provider-default-by-target-sdk"
            elif c["has_intent_filter"]:
                if target is not None and target >= 31:
                    c["exported"] = None
                    c["exported_source"] = "missing-required-exported"
                    c["exported_warning"] = (
                        f"{ctype} {c['name']} has an intent-filter but no "
                        f"android:exported with targetSdk {target} "
                        "(>= 31): Android 12+ refuses to install this; "
                        "exported state is unknown, not inferred")
                else:
                    c["exported"] = True
                    c["exported_source"] = "inferred-from-intent-filter"
                    if target is None:
                        c["exported_warning"] = (
                            "targetSdk unknown; exported inferred from "
                            "intent-filter using the pre-Android-12 default")
            else:
                c["exported"] = False
                c["exported_source"] = "inferred-no-intent-filter"
            if c["exported_warning"]:
                warnings.append(c["exported_warning"])
    report["permissions"] = sorted(set(report["permissions"]))
    report["exported_components"] = [
        {"type": t, "name": c["name"]}
        for t, comps in report["components"].items() for c in comps
        if c["exported"] is True]
    return report


def render_text(r):
    mb = r["size_bytes"] / 1e6
    version = f"{r['version_name']} (code {r['version_code']}"
    if r.get("version_code_major") is not None:
        version += f", major {r['version_code_major']}, " \
                   f"full {r.get('version_code_full')}"
    version += ")"
    signing = r["signing"]
    lines = [f"APK inspection: {r['file']} ({mb:.2f} MB, {r['entry_count']} entries)",
             f"  sha256        {r['sha256']}",
             f"  package       {r['package']}",
             f"  version       {version}",
             f"  sdk           min {r['min_sdk']} · target {r['target_sdk']}"
             + (f" · max {r['max_sdk']}" if r["max_sdk"] else "")
             + (f" · compile {r['compile_sdk']}" if r.get("compile_sdk") else ""),
             f"  dex files     {len(r['dex_files'])}"
             + "".join(f"\n                  {d['name']} ({d['size_bytes']/1e6:.2f} MB)"
                       for d in r["dex_files"]),
             f"  native ABIs   {', '.join(r['native_libs']) or 'none'}"
             + "".join(f"\n                  {abi}: {len(libs)} libs"
                       for abi, libs in r["native_libs"].items()),
             f"  resources.arsc {'stored (uncompressed)' if r['resources_arsc'] and r['resources_arsc']['stored_uncompressed'] else 'compressed/missing'}",
             f"  v1 signing    {', '.join(signing['v1_jar_entries']) or 'none'}",
             f"  signing block {'present, schemes: ' + (', '.join(signing['schemes_present']) or 'unknown') if signing['signing_block_present'] else 'absent'}",
             f"  signing       verified={str(signing['verified']).lower()}"
             + (f" (by {signing['verified_by']})" if signing["verified_by"]
                else " (not verified — run apksigner)"),
             f"  permissions   {len(r['permissions'])}"]
    lines += [f"                  {p}" for p in r["permissions"]]
    for t, comps in r["components"].items():
        if comps:
            exported = sum(1 for c in comps if c["exported"] is True)
            unknown = sum(1 for c in comps if c["exported"] is None)
            lines.append(f"  {t:<14}{len(comps)} ({exported} exported"
                         + (f", {unknown} unknown" if unknown else "") + ")")
    lines.append(f"  exported total {len(r['exported_components'])}")
    lines += [f"                  [{c['type']}] {c['name']}"
              for c in r["exported_components"]]
    if r.get("warnings"):
        lines.append(f"  warnings      {len(r['warnings'])}")
        lines += [f"                  ! {w}" for w in r["warnings"]]
    return "\n".join(lines)


def render_md(r):
    return ("# Phase 1 inspection — " + r["file"] + "\n\n```text\n"
            + render_text(r) + "\n```\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("apk")
    ap.add_argument("--json", action="store_true", help="machine-readable JSON")
    ap.add_argument("--md", action="store_true", help="Markdown report")
    ap.add_argument("--max-apk-size", type=int, default=None,
                    help=f"max APK bytes (default {DEFAULT_MAX_APK_SIZE}, "
                         "env INSPECT_APK_MAX_SIZE)")
    ap.add_argument("--max-entries", type=int, default=None,
                    help=f"max ZIP entries (default {DEFAULT_MAX_ENTRIES}, "
                         "env INSPECT_APK_MAX_ENTRIES)")
    ap.add_argument("--max-manifest-size", type=int, default=None,
                    help="max decompressed AndroidManifest.xml bytes "
                         f"(default {DEFAULT_MAX_MANIFEST_SIZE}, "
                         "env INSPECT_APK_MAX_MANIFEST_SIZE)")
    ap.add_argument("--no-apksigner", action="store_true",
                    help="do not invoke apksigner even if available")
    a = ap.parse_args(argv)
    try:
        r = inspect(a.apk, max_apk_size=a.max_apk_size,
                    max_entries=a.max_entries,
                    max_manifest_size=a.max_manifest_size,
                    use_apksigner=not a.no_apksigner)
    except InspectError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except (OSError, zipfile.BadZipFile, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(r, indent=2) if a.json
          else render_md(r) if a.md else render_text(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
