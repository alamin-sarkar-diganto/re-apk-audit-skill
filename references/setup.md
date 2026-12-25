# Setup — tools for re-apk-audit (agent Linux environment)

This skill runs inside the agent's own Linux environment (the Muse VM).
The user/developer's OS does not matter and nothing is installed on
their machine. Install once **in the agent environment**, verify, then
copy `templates/config.example.env` to `config.env` and fill in the
agent-side paths. Everything here is free.

**Pinned versions:** install the exact versions in `tools.lock` at the
repo root (jadx, apktool, kotlinc, bundletool: version + download URL)
so inspection/build results are reproducible across agents. Where
`tools.lock` says `sha256=TODO-verify`, the hash has not been verified
against upstream yet — check it against the upstream release
page/checksum before first use and record the verified hash; never
invent one, and say plainly in reports when a tool is unverified.

## Required

### JDK 17
- Linux (Ubuntu/Debian): `sudo apt install openjdk-17-jdk`
- Verify: `java -version` → 17.x

### Android SDK build-tools
Install via Android Studio's SDK Manager or the command-line tools.
With the command-line tools, put them on PATH first and accept licenses:
```bash
export SDK="$HOME/android-sdk"   # your SDK location
export PATH="$SDK/cmdline-tools/latest/bin:$SDK/platform-tools:$PATH"
yes | sdkmanager --licenses
sdkmanager "build-tools;36.0.0" "platforms;android-36" "platform-tools"
```
Verify: `$BT/aapt version`, `adb version` (BT = `$SDK/build-tools/36.0.0`).
`TARGET_SDK=36` is the build default, so `platforms;android-36` is
required even if the reference app targets something older.

### kotlinc (manual build route)
Pinned: **2.5.0** — `kotlin-compiler-2.5.0.zip` from JetBrains' GitHub
releases (URL in `tools.lock`), unzip anywhere, set `KOTLINC_HOME`.
Verify: `kotlinc -version` → 2.5.0.
Skip this if you build with Gradle/Android Studio instead.

### jadx + apktool
- jadx: pinned **1.5.7** — release zip from the jadx GitHub repo
  (URL in `tools.lock`); verify `jadx --version` → 1.5.7.
- apktool: pinned **3.0.3** — jar + wrapper script from the apktool
  GitHub releases (URL in `tools.lock`); verify
  `apktool --version` → 3.0.3. Note apktool 3.x changed some CLI
  option names vs 2.x — check `apktool --help` before reusing old
  command lines.

### zip + unzip (manual build script)
The manual `templates/build-apk.sh` shells out to `zip`/`unzip`.
Linux (Ubuntu/Debian): `sudo apt install zip unzip`.
Verify: `zip -v | head -1; unzip -v | head -1`.

### bundletool (AAB)
Pinned: **1.18.3** — `bundletool-all-1.18.3.jar` from the bundletool
GitHub releases (URL in `tools.lock`).
Verify: `java -jar bundletool.jar version` → 1.18.3.

## GitHub emulator lab (if no local emulator/device)

1. Create a repo for tests. **Private** if reference APKs will be pushed
   (they must never go public); public only for your own apps when you
   want unlimited free Actions minutes.
2. Copy `templates/emulator-test.yml` to
   `.github/workflows/emulator-test.yml` in that repo.
3. Push your APK as `apk/app.apk`; the workflow installs, launches,
   screenshots, and uploads screenshot + ui.xml + logcat as artifacts.
4. Set workflow inputs `package`/`activity` per app, or edit the defaults.

## Optional layers

- **Robolectric** (Phase 4, **experimental**): not bundled or tested
  by this skill — guidance only. Minimal setup in a Gradle project:
  add Robolectric + JUnit as `testImplementation` dependencies (pin
  versions compatible with your AGP/Kotlin), annotate tests with
  `@RunWith(RobolectricTestRunner::class)`, and enable native graphics
  mode for screenshots. If it does not come up quickly, skip it;
  emulator proof (Phases 5–6) is the gate, Robolectric is not.
- **Deep RE** (Phase 1): REA CLI, Ghidra, Frida, mitmproxy — only when
  jadx/apktool evidence is not enough (native code, network behavior).
  Install from each project's official releases; verify with their
  `--version`/`doctor` commands.

## Verify everything at once

```bash
source ./config.env
java -version; "$BT/aapt" version; adb version
jadx --version; apktool --version
java -jar "$BUNDLETOOL" version
"$KOTLINC_HOME/bin/kotlinc" -version   # manual route only
```

Also compare each `--version` output against `tools.lock`; a mismatch
is a setup problem too — record the actual versions in the evidence
pack either way.

Any failure here is a setup problem — fix it before Phase 1, and tell
the user plainly which layer is unavailable and what that limits.
