# Commands — copy-paste snippets per phase

Everything here is driven by your own `config.env` (copy
`templates/config.example.env`, fill in your paths). No machine-specific
paths, no tokens in commands. Source the config first, every session:

```bash
source ./config.env   # JAVA_HOME, SDK, BT, AJ, KOTLINC_HOME, RE_DIR, APPS_DIR
```

## Phase 1 — RE inspection

```bash
mkdir -p "$RE_DIR/<appname>"
sha256sum <app>.apk
"$BT/apksigner" verify --print-certs <app>.apk
"$BT/aapt" dump badging <app>.apk        # package, version, SDK, launchable activity
"$BT/aapt" dump permissions <app>.apk
"$BT/aapt" dump xmltree <app>.apk AndroidManifest.xml | grep -A2 exported
apktool d <app>.apk -o "$RE_DIR/<appname>/apktool"
jadx -d "$RE_DIR/<appname>/jadx" <app>.apk
# Split packages (.apks/.apkm/.xapk): unzip the bundle, inspect base.apk,
# and note each split (config/native) separately in the report.
```

## Phase 2 — Reference walkthrough (emulator)

Local device/emulator:

```bash
adb install -r <app>.apk
adb shell am start -n <package>/<activity>
adb shell uiautomator dump /sdcard/ui.xml && adb pull /sdcard/ui.xml ui.xml
adb shell input tap <x> <y>              # bounds come from ui.xml
adb shell screencap -p /sdcard/shot.png && adb pull /sdcard/shot.png ref-<panel>.png
adb logcat -d | tail -200 > logcat.txt
```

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
VERSION_CODE=1 VERSION_NAME=1.0 bash templates/build-apk.sh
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
delivery: badging, signature verify, screenshot, `ui.xml`, logcat tail,
toolchain versions (and hashes for manual builds).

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
