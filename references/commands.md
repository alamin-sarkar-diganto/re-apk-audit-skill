# Commands — copy-paste snippets per phase

Everything here is driven by your own `config.env` (copy
`templates/config.example.env`, fill in your paths). No machine-specific
paths, no tokens in commands. Source the config first, every session:

```bash
source ./config.env   # JAVA_HOME, SDK, BT, AJ, KOTLINC_HOME, RE_DIR, APPS_DIR
```

## Untrusted APK handling (before any Phase 1 command)

A reference APK is untrusted input: parsing it is parsing hostile data,
and jadx/apktool are parsers with a real attack surface. Full rules in
`SKILL.md` ("Untrusted APK handling"); the command-level version:

```bash
# 1. Isolated workdir — fresh, dedicated, outside any repo checkout.
export RE_WORK="$(mktemp -d "$RE_DIR/inspect-XXXXXX")"
cd "$RE_WORK"

# 2. No secrets in the environment for inspection/decompile commands.
#    config.env carries paths only; strip anything sensitive explicitly:
env -u GITHUB_TOKEN -u GH_TOKEN -u KEYSTORE_PASS -u KEY_PASS \
  python3 /path/to/scripts/inspect_apk.py <app>.apk --json > inspection.json

# 3. Parser risk: bound jadx/apktool with a timeout; a crash/hang on a
#    crafted APK is a finding to report, not a loop to retry.
timeout 600 jadx -d "$RE_WORK/jadx" <app>.apk
timeout 600 apktool d <app>.apk -o "$RE_WORK/apktool"

# 4. Zip path-traversal guard: NEVER blindly unzip an APK/split bundle.
#    List entries first; reject absolute paths, .. components, symlinks.
python3 - <bundle.apks> <<'EOF'
import sys, zipfile
bad = []
with zipfile.ZipFile(sys.argv[1]) as z:
    for i in z.infolist():
        name = i.filename
        is_link = (i.external_attr >> 16) & 0o170000 == 0o120000
        if name.startswith("/") or ".." in name.split("/") or is_link:
            bad.append(name)
print("\n".join(bad) if bad else "entries OK")
sys.exit(1 if bad else 0)
EOF
# Extract only if it prints "entries OK", and only inside "$RE_WORK".
```

- **Never execute an unknown APK on the host** — no extracted scripts,
  binaries, or native `.so` files. Execution happens only in the
  emulator/device lab, network off for untrusted references where
  possible: `adb shell svc wifi disable`, `adb shell svc data disable`
  (or airplane mode) before launch.
- **Private repo only** for the APK, decompiled output, screenshots,
  `ui.xml`, and logcat artifacts. Nothing reference-derived goes public.
- **Redact logcat before upload/share** — tokens, credentialed URLs,
  emails, and device IDs leak through it:

```bash
adb logcat -d | tail -200 \
  | sed -E 's/(token|password|passwd|secret|api[_-]?key|authorization)[=: ]+[^ ]+/\1=<redacted>/Ig;
            s#https?://[^/@ ]+@#https://<redacted>@#g;
            s/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/<email>/g' \
  > logcat.txt
# Eyeball logcat.txt before it leaves the private repo — the sed above
# is a first pass, not proof nothing sensitive remains.
```

## Phase 1 — RE inspection

```bash
mkdir -p "$RE_DIR/<appname>"
sha256sum <app>.apk
"$BT/apksigner" verify --print-certs <app>.apk
"$BT/aapt" dump badging <app>.apk        # package, version, SDK, launchable activity
"$BT/aapt" dump permissions <app>.apk
"$BT/aapt" dump xmltree <app>.apk AndroidManifest.xml | grep -A2 exported
timeout 600 apktool d <app>.apk -o "$RE_DIR/<appname>/apktool"
timeout 600 jadx -d "$RE_DIR/<appname>/jadx" <app>.apk
# One-command first pass (bounded caps; exit 2 = rejected/unreadable):
python3 scripts/inspect_apk.py <app>.apk --json > inspection.json
# signing.verified is false unless apksigner verify actually ran and
# succeeded — signing-entry presence alone is not verification.
# Split packages (.apks/.apkm/.xapk): run the path-traversal guard
# above first, extract inside the isolated workdir only, inspect
# base.apk, and note each split (config/native) separately.
```

## Phase 2 — Reference walkthrough (emulator)

Local device/emulator:

```bash
adb install -r <app>.apk
adb shell am start -n <package>/<activity>
adb shell uiautomator dump /sdcard/ui.xml && adb pull /sdcard/ui.xml ui.xml
adb shell input tap <x> <y>              # bounds come from ui.xml
adb shell screencap -p /sdcard/shot.png && adb pull /sdcard/shot.png ref-<panel>.png
adb logcat -d | tail -200 > logcat.txt   # redact before upload/share (above)
```

Untrusted reference: disable networking before launch where possible
(`adb shell svc wifi disable; adb shell svc data disable`), and keep
every artifact in the private test-lab repo.

GitHub Actions instead: copy `templates/emulator-test.yml` into your own
test-lab repo (private if a reference APK is pushed), push the APK as
`apk/app.apk`, and read the uploaded screenshot/ui.xml/logcat artifacts.
Trigger it from the CLI if you use `gh`:

```bash
gh workflow run emulator-test.yml --repo "$TEST_LAB_REPO" \
  -f package=<package> -f activity=<activity>
gh run watch --repo "$TEST_LAB_REPO"
```

## Phase 3 — Build

Gradle route (normal machines):

```bash
cd "$APPS_DIR/<yourapp>" && ./gradlew assembleDebug bundleRelease
```

Manual route (no Gradle): read `templates/build-apk.sh` first, then

```bash
source ./config.env
APP_DIR="$APPS_DIR/<yourapp>" APP_NAME=MyApp PKG_PATH=com/example/myapp \
VERSION_CODE=1 VERSION_NAME=1.0 TARGET_SDK=36 bash templates/build-apk.sh
# TARGET_SDK defaults to 36; set it explicitly here so the evidence
# pack shows the target that was actually built.
```

Static audit of the result:

```bash
"$BT/apksigner" verify --print-certs "$APPS_DIR/<yourapp>/build/MyApp.apk"
"$BT/aapt" dump badging "$APPS_DIR/<yourapp>/build/MyApp.apk" | head -5
```

## Phase 5/6 — Emulator run + screenshot audit

Same install/launch/screenshot commands as Phase 2, against your rebuild.
Save shots as `mine-<panel>.png`, pair each with `ref-<panel>.png`, and
write the difference list before claiming parity. Evidence pack per
delivery: badging, signature verify, screenshot, `ui.xml`, redacted
logcat tail, toolchain versions vs `tools.lock` (and hashes for manual
builds).

```bash
# Diff score per panel; --min-score gates (exit 1 below, 2 on error).
python3 scripts/diff_score.py ref-<panel>.png mine-<panel>.png \
  --diff-out diff-<panel>.png --min-score 90
# Aspect-ratio mismatch FAILS by default (exit 2). Only when the
# difference is understood (e.g. emulator density) add --allow-resize:
python3 scripts/diff_score.py ref-<panel>.png mine-<panel>.png --allow-resize
```

Emulator gate: if the process is not alive after launch, the workflow
job fails even though artifacts upload — read the logcat artifact,
fix, re-run. Never weaken the gate for a green run.

## Phase 7 — Final device test

```bash
adb install -r <yourapp>.apk
adb shell am start -n <package>/<activity>
adb shell pidof <package>                # process alive?
```

Work-profile / secondary-user installs, when available:

```bash
adb shell pm list users
adb install --user <user-id> -r <yourapp>.apk
```
