"""Tests for scripts/inspect_apk.py with synthetic APK fixtures.

All fixtures (binary AXML manifests, zips, signing blocks) are generated
in code here; no binary blobs are committed.
"""
import hashlib
import importlib.util
import io
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
import warnings
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "inspect_apk.py"
spec = importlib.util.spec_from_file_location("inspect_apk", SCRIPT)
inspect_apk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inspect_apk)


# ---------------- synthetic AXML builder ----------------
def _enc_len(n):
    if n < 0x80:
        return bytes([n])
    return bytes([0x80 | (n >> 8), n & 0xFF])


def build_axml(root, utf16=False):
    """root = (name, {attr: value}, [children]); values str/int/bool."""
    strings = []

    def intern(s):
        if s not in strings:
            strings.append(s)
        return strings.index(s)

    def collect(node):
        name, attrs, children = node
        intern(name)
        for key, value in attrs.items():
            intern(key)
            if isinstance(value, str):
                intern(value)
        for child in children:
            collect(child)

    collect(root)
    # string pool (UTF-8 by default, UTF-16 like many real APKs)
    pool_data, offsets = b"", []
    for s in strings:
        offsets.append(len(pool_data))
        if utf16:
            pool_data += struct.pack("<H", len(s)) \
                + s.encode("utf-16-le") + b"\0\0"
        else:
            encoded = s.encode("utf-8")
            pool_data += _enc_len(len(s)) + _enc_len(len(encoded)) \
                + encoded + b"\0"
    while len(pool_data) % 4:
        pool_data += b"\0"
    header_size = 28
    strings_start = header_size + 4 * len(strings)
    pool = struct.pack("<HHI", 0x0001, header_size,
                       strings_start + len(pool_data))
    pool += struct.pack("<IIIII", len(strings), 0,
                        0 if utf16 else 1 << 8, strings_start, 0)
    pool += b"".join(struct.pack("<I", o) for o in offsets)
    pool += pool_data

    def start_chunk(node):
        name, attrs, _ = node
        out = struct.pack("<HHI", 0x0102, 16, 36 + 20 * len(attrs))
        out += struct.pack("<II", 0, 0xFFFFFFFF)            # line, comment
        out += struct.pack("<IIHHHHHH", 0xFFFFFFFF, intern(name),
                           20, 20, len(attrs), 0, 0, 0)
        for key, value in attrs.items():
            if isinstance(value, bool):
                raw, vtype, vdata = 0xFFFFFFFF, 0x12, int(value)
            elif isinstance(value, int):
                raw, vtype, vdata = 0xFFFFFFFF, 0x10, value & 0xFFFFFFFF
            else:
                raw = vdata = intern(str(value))
                vtype = 0x03
            out += struct.pack("<IIIHBBI", 0xFFFFFFFF, intern(key), raw,
                               8, 0, vtype, vdata)
        return out

    def end_chunk(node):
        return (struct.pack("<HHI", 0x0103, 16, 24)
                + struct.pack("<II", 0, 0xFFFFFFFF)
                + struct.pack("<II", 0xFFFFFFFF, intern(node[0])))

    def emit(node):
        out = start_chunk(node)
        for child in node[2]:
            out += emit(child)
        return out + end_chunk(node)

    body = pool + emit(root)
    return struct.pack("<HHI", 0x0003, 8, 8 + len(body)) + body


def manifest_bytes(package="com.example.app", target=34, min_sdk=24,
                   version_code=7, version_major=None, compile_sdk=34,
                   permissions=(), components=(), extra_manifest=None,
                   utf16=False):
    manifest_attrs = {"versionCode": version_code, "versionName": "1.2.3"}
    if package is not None:
        manifest_attrs["package"] = package
    if version_major is not None:
        manifest_attrs["versionCodeMajor"] = version_major
    if compile_sdk is not None:
        manifest_attrs["compileSdkVersion"] = compile_sdk
        manifest_attrs["compileSdkVersionCodename"] = str(compile_sdk)
    if extra_manifest:
        manifest_attrs.update(extra_manifest)
    children = []
    sdk_attrs = {}
    if min_sdk is not None:
        sdk_attrs["minSdkVersion"] = min_sdk
    if target is not None:
        sdk_attrs["targetSdkVersion"] = target
    if sdk_attrs:
        children.append(("uses-sdk", sdk_attrs, []))
    for perm in permissions:
        if isinstance(perm, tuple):
            name, max_sdk = perm
            attrs = {"name": name}
            if max_sdk is not None:
                attrs["maxSdkVersion"] = max_sdk
        else:
            attrs = {"name": perm}
        children.append(("uses-permission", attrs, []))
    comp_nodes = []
    for comp in components:
        attrs = {"name": comp["name"]}
        if comp.get("exported") is not None:
            attrs["exported"] = comp["exported"]
        if comp.get("permission"):
            attrs["permission"] = comp["permission"]
        if comp.get("authorities"):
            attrs["authorities"] = comp["authorities"]
        kids = []
        if comp.get("intent_filter"):
            kids.append(("intent-filter", {}, [
                ("action", {"name": "android.intent.action.MAIN"}, [])]))
        comp_nodes.append((comp["type"], attrs, kids))
    children.append(("application", {"label": "Example"}, comp_nodes))
    return build_axml(("manifest", manifest_attrs, children), utf16=utf16)


def signing_block(ids):
    pairs = b""
    for pair_id in ids:
        payload = b"\x00" * 16
        pairs += struct.pack("<QI", 4 + len(payload), pair_id) + payload
    size_field = len(pairs) + 24
    return (struct.pack("<Q", size_field) + pairs
            + struct.pack("<Q", size_field) + b"APK Sig Block 42")


def make_apk(path, manifest=None, entries=(), signing_ids=()):
    """entries: list of (name, bytes); duplicates allowed."""
    buf = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # duplicate-name warning
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("AndroidManifest.xml",
                       manifest if manifest is not None else manifest_bytes())
            for name, data in entries:
                z.writestr(name, data)
    data = buf.getvalue()
    if signing_ids:
        eocd = data.rfind(b"PK\x05\x06")
        cd_offset = struct.unpack_from("<I", data, eocd + 16)[0]
        block = signing_block(signing_ids)
        data = (data[:cd_offset] + block + data[cd_offset:eocd]
                + data[eocd:eocd + 16]
                + struct.pack("<I", cd_offset + len(block))
                + data[eocd + 20:])
    Path(path).write_bytes(data)
    return data


def patch_uncompressed_size(data, entry_name, fake_size):
    """Lie about an entry's decompressed size in local+central headers."""
    data = bytearray(data)
    pos = 0
    while True:
        pos = data.find(b"PK\x03\x04", pos)
        if pos == -1:
            break
        name_len, extra_len = struct.unpack_from("<HH", data, pos + 26)
        name = bytes(data[pos + 30:pos + 30 + name_len]).decode()
        if name == entry_name:
            struct.pack_into("<I", data, pos + 22, fake_size)
        pos += 30 + name_len + extra_len
    pos = 0
    while True:
        pos = data.find(b"PK\x01\x02", pos)
        if pos == -1:
            break
        name_len, extra_len, comment_len = struct.unpack_from(
            "<HHH", data, pos + 28)
        name = bytes(data[pos + 46:pos + 46 + name_len]).decode()
        if name == entry_name:
            struct.pack_into("<I", data, pos + 24, fake_size)
        pos += 46 + name_len + extra_len + comment_len
    return bytes(data)


class InspectApkTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.apk = self.dir / "app.apk"

    def tearDown(self):
        self.tmp.cleanup()

    def inspect(self, **kw):
        kw.setdefault("use_apksigner", False)
        return inspect_apk.inspect(str(self.apk), **kw)

    def run_cli(self, *args):
        env = dict(os.environ, INSPECT_APK_NO_APKSIGNER="1")
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.apk), *args],
            capture_output=True, text=True, timeout=60, env=env)

    # ---- happy path / F-14 fields ----
    def test_basic_fields_and_f14(self):
        make_apk(self.apk,
                 manifest=manifest_bytes(
                     version_code=7, version_major=2, compile_sdk=35,
                     permissions=[("android.permission.CAMERA", 28),
                                  "android.permission.INTERNET"],
                     components=[{"type": "activity", "name": ".Main",
                                  "exported": True,
                                  "permission": "com.example.GUARD",
                                  "intent_filter": True}]),
                 entries=[("classes.dex", b"dex1"),
                          ("classes2.dex", b"dex2"),
                          ("assets/nested.dex", b"not-root"),
                          ("lib/arm64-v8a/libfoo.so", b"\x7fELF"),
                          ("lib/x86_64/nested/libbar.so", b"bad-layout"),
                          ("resources.arsc", b"arsc")])
        r = self.inspect()
        self.assertEqual(r["schema_version"], 2)
        self.assertEqual(r["package"], "com.example.app")
        self.assertEqual(r["version_code"], 7)
        self.assertEqual(r["version_code_major"], 2)
        self.assertEqual(r["version_code_full"], (2 << 32) | 7)
        self.assertEqual(r["compile_sdk"], 35)
        self.assertEqual(r["target_sdk"], 34)
        self.assertEqual(r["permissions"],
                         ["android.permission.CAMERA",
                          "android.permission.INTERNET"])
        details = {d["name"]: d for d in r["permission_details"]}
        self.assertEqual(
            details["android.permission.CAMERA"]["max_sdk_version"], 28)
        self.assertIsNone(
            details["android.permission.INTERNET"]["max_sdk_version"])
        # dex: root classes*.dex only
        self.assertEqual([d["name"] for d in r["dex_files"]],
                         ["classes.dex", "classes2.dex"])
        self.assertEqual([d["name"] for d in r["other_dex_files"]],
                         ["assets/nested.dex"])
        # lib ABI: exact lib/<abi>/<name>.so only
        self.assertEqual(list(r["native_libs"]), ["arm64-v8a"])
        self.assertEqual(r["native_libs"]["arm64-v8a"][0]["name"], "libfoo.so")
        self.assertTrue(any("libbar.so" in w for w in r["warnings"]))
        comp = r["components"]["activity"][0]
        self.assertEqual(comp["permission"], "com.example.GUARD")
        self.assertTrue(comp["exported"])
        self.assertEqual(comp["exported_source"], "explicit")
        self.assertEqual(r["sha256"],
                         hashlib.sha256(self.apk.read_bytes()).hexdigest())

    def test_utf16_string_pool(self):
        make_apk(self.apk, manifest=manifest_bytes(
            utf16=True,
            components=[{"type": "activity", "name": ".Main",
                         "exported": True, "intent_filter": True}]))
        r = self.inspect()
        self.assertEqual(r["package"], "com.example.app")
        self.assertEqual(r["components"]["activity"][0]["name"], ".Main")

    def test_json_cli(self):
        make_apk(self.apk)
        proc = self.run_cli("--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        r = json.loads(proc.stdout)
        self.assertEqual(r["package"], "com.example.app")
        self.assertIn("warnings", r)

    # ---- F-02/F-03 bounded processing ----
    def test_bomb_manifest_rejected_by_declared_size(self):
        data = make_apk(self.apk)
        bomb = patch_uncompressed_size(
            data, "AndroidManifest.xml",
            inspect_apk.DEFAULT_MAX_MANIFEST_SIZE + 1)
        self.apk.write_bytes(bomb)
        with self.assertRaises(inspect_apk.InspectError) as ctx:
            self.inspect()
        self.assertIn("exceeds cap", str(ctx.exception))
        proc = self.run_cli("--json")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("exceeds cap", proc.stderr)

    def test_manifest_cap_configurable(self):
        make_apk(self.apk)
        with self.assertRaises(inspect_apk.InspectError):
            self.inspect(max_manifest_size=16)
        proc = self.run_cli("--max-manifest-size", "16")
        self.assertEqual(proc.returncode, 2)

    def test_max_apk_size_and_entries(self):
        make_apk(self.apk, entries=[("a.txt", b"x"), ("b.txt", b"y")])
        with self.assertRaises(inspect_apk.InspectError):
            self.inspect(max_apk_size=10)
        with self.assertRaises(inspect_apk.InspectError):
            self.inspect(max_entries=2)  # manifest + 2 files = 3
        self.assertEqual(self.inspect(max_entries=3)["entry_count"], 3)

    def test_env_caps(self):
        make_apk(self.apk)
        with unittest.mock.patch.dict(os.environ,
                                      {"INSPECT_APK_MAX_SIZE": "10"}):
            with self.assertRaises(inspect_apk.InspectError):
                self.inspect()
        with unittest.mock.patch.dict(os.environ,
                                      {"INSPECT_APK_MAX_SIZE": "bogus"}):
            with self.assertRaises(inspect_apk.InspectError):
                self.inspect()

    def test_malformed_manifest_exit2(self):
        good = manifest_bytes()
        for bad in (good[:len(good) // 2],          # truncated
                    b"not axml at all........",     # bad magic
                    b"",                            # empty
                    good[:-10]):                    # missing end chunks
            make_apk(self.apk, manifest=bad)
            proc = self.run_cli("--json")
            self.assertEqual(proc.returncode, 2, bad[:20])
            self.assertIn("error:", proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)

    def test_corrupt_string_pool_rejected(self):
        data = bytearray(manifest_bytes())
        # string-pool chunk starts at offset 8; inflate its string count
        struct.pack_into("<I", data, 8 + 8, 0x00FFFFFF)
        make_apk(self.apk, manifest=bytes(data))
        proc = self.run_cli()
        self.assertEqual(proc.returncode, 2)
        self.assertIn("string pool", proc.stderr)

    def test_missing_package_is_error(self):
        make_apk(self.apk, manifest=manifest_bytes(package=None))
        proc = self.run_cli("--json")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("package", proc.stderr)

    def test_not_a_zip_and_missing_manifest(self):
        self.apk.write_bytes(b"definitely not a zip file........")
        self.assertEqual(self.run_cli().returncode, 2)
        with zipfile.ZipFile(self.apk, "w") as z:
            z.writestr("classes.dex", b"dex")
        proc = self.run_cli()
        self.assertEqual(proc.returncode, 2)
        self.assertIn("AndroidManifest.xml missing", proc.stderr)

    def test_duplicate_entry_warning(self):
        make_apk(self.apk, entries=[("classes.dex", b"one"),
                                    ("classes.dex", b"two")])
        r = self.inspect()
        self.assertEqual(r["duplicate_entries"], ["classes.dex"])
        self.assertTrue(any("duplicate ZIP entry: classes.dex" in w
                            for w in r["warnings"]))

    # ---- F-04 exported inference ----
    def test_exported_missing_target31_is_null_with_warning(self):
        make_apk(self.apk, manifest=manifest_bytes(
            target=31,
            components=[{"type": "activity", "name": ".Main",
                         "intent_filter": True},
                        {"type": "service", "name": ".Svc",
                         "intent_filter": False}]))
        r = self.inspect()
        main = r["components"]["activity"][0]
        self.assertIsNone(main["exported"])
        self.assertEqual(main["exported_source"],
                         "missing-required-exported")
        self.assertIn("android:exported", main["exported_warning"])
        self.assertTrue(any(".Main" in w for w in r["warnings"]))
        self.assertEqual(r["exported_components"], [])
        svc = r["components"]["service"][0]
        self.assertFalse(svc["exported"])

    def test_exported_inferred_pre31(self):
        make_apk(self.apk, manifest=manifest_bytes(
            target=30,
            components=[{"type": "receiver", "name": ".Boot",
                         "intent_filter": True}]))
        comp = self.inspect()["components"]["receiver"][0]
        self.assertTrue(comp["exported"])
        self.assertEqual(comp["exported_source"],
                         "inferred-from-intent-filter")

    def test_provider_default_by_target_sdk(self):
        for target, expected in ((16, True), (17, False), (34, False)):
            make_apk(self.apk, manifest=manifest_bytes(
                target=target, min_sdk=min(24, target),
                components=[{"type": "provider", "name": ".P",
                             "authorities": "com.example.app.p"}]))
            comp = self.inspect()["components"]["provider"][0]
            self.assertEqual(comp["exported"], expected, target)
            self.assertEqual(comp["exported_source"],
                             "provider-default-by-target-sdk")
            self.assertEqual(comp["authorities"], "com.example.app.p")

    def test_intent_filter_attributed_to_owning_component_only(self):
        make_apk(self.apk, manifest=manifest_bytes(
            target=30,
            components=[{"type": "activity", "name": ".A",
                         "intent_filter": True},
                        {"type": "activity", "name": ".B",
                         "intent_filter": False}]))
        a, b = self.inspect()["components"]["activity"]
        self.assertTrue(a["has_intent_filter"])
        self.assertFalse(b["has_intent_filter"])
        self.assertFalse(b["exported"])

    # ---- F-08 signing ----
    def test_signing_block_v2_v3_present_but_not_verified(self):
        make_apk(self.apk, signing_ids=[0x7109871A, 0xF05368C0])
        signing = self.inspect()["signing"]
        self.assertTrue(signing["signing_block_present"])
        self.assertEqual(signing["schemes_present"], ["v2", "v3"])
        self.assertIs(signing["verified"], False)
        self.assertIsNone(signing["verified_by"])

    def test_no_signing_block_and_v1_entries(self):
        make_apk(self.apk, entries=[("META-INF/CERT.RSA", b"\x30\x82fake"),
                                    ("META-INF/CERT.SF", b"sig")])
        signing = self.inspect()["signing"]
        self.assertFalse(signing["signing_block_present"])
        self.assertEqual(signing["schemes_present"], [])
        self.assertEqual(signing["v1_jar_entries"],
                         ["META-INF/CERT.RSA", "META-INF/CERT.SF"])
        self.assertIs(signing["verified"], False)
        self.assertFalse(signing["debug_cert_suspected"])

    def test_debug_cert_suspected(self):
        make_apk(self.apk, entries=[
            ("META-INF/ANDROID.RSA",
             b"\x30\x82....CN=Android Debug,O=Android....")])
        r = self.inspect()
        self.assertTrue(r["signing"]["debug_cert_suspected"])
        self.assertTrue(any("debug" in w.lower() for w in r["warnings"]))

    def test_text_report_never_claims_verified(self):
        make_apk(self.apk, signing_ids=[0x7109871A])
        proc = self.run_cli()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("verified=false", proc.stdout)


if __name__ == "__main__":
    unittest.main()
