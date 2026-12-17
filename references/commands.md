# re-apk-audit — command snippets

## RE inspection
```bash
source ~/workspace/tools/rea-env.sh
SDK=~/workspace/tools/android-sdk; BT=$SDK/build-tools/35.0.0
$BT/aapt dump badging <app>.apk
$BT/aapt dump permissions <app>.apk
apktool d <app>.apk -o ~/workspace/re/<app>/apktool
jadx -d ~/workspace/re/<app>/jadx <app>.apk
rea inspect-artifact <app>.apk --json
rea doctor   # healthy check, only when needed
```

## Build APK (manual, no Gradle)
See SKILL.md Phase 3. Template: `~/workspace/apps/posterlab/build.sh`.
AAB: aapt2 `--proto-format` → base/{manifest/AndroidManifest.xml,
resources.pb,dex/classes.dex} → base.zip →
`java -jar ~/workspace/tools/bundletool.jar build-bundle --modules=base.zip --output=<App>.aab`
→ `java -jar ~/workspace/tools/bundletool.jar validate --bundle=<App>.aab`

## Robolectric
```bash
~/workspace/tools/run-android-test.sh <app-dir> <test-java-file> <test-class> <shot-png>
```

## GitHub emulator
```bash
python3 ~/workspace/custom-connectors/custom.github/bin/github.py whoami
python3 ~/workspace/custom-connectors/custom.github/bin/github.py put-file \
  alamin-sarkar-diganto android-test-lab apk/app.apk "test build" /path/to/app.apk
# push triggers run; poll Actions API, download screenshot artifact
```
Workflow inputs: package, activity. Artifacts: screenshot.png, ui.xml, logcat.txt.

## Feature walkthrough taps (inside workflow script)
```bash
adb shell uiautomator dump /sdcard/ui.xml && adb pull /sdcard/ui.xml
adb shell input tap <x> <y>; sleep 2
adb shell screencap -p /sdcard/shot.png && adb pull /sdcard/shot.png
adb logcat -d | tail -200
```

## Work-profile final test
Read `~/workspace/tools/adb-tailscale/README.md` first.
`/opt/hatch/bin/tailscale status` for phone 100.x address; forwarder:
`~/workspace/tools/adb-tailscale/connect_forward.py`.
Pair only when beb is ready with fresh code; tell him before screenshot/tap.
