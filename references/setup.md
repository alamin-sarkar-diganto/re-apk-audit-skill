# Setup — tools for re-apk-audit (agent Linux environment)

This skill runs inside the agent's own Linux environment (the Muse VM).
The user/developer's OS does not matter and nothing is installed on
their machine. Install once **in the agent environment**, verify, then
copy `templates/config.example.env` to `config.env` and fill in the
agent-side paths. Everything here is free.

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
sdkmanager "build-tools;35.0.0" "platforms;android-35" "platform-tools"
```
Verify: `$BT/aapt version`, `adb version` (BT = `$SDK/build-tools/35.0.0`).

### kotlinc (manual build route)
Download the Kotlin compiler release zip from JetBrains' GitHub releases,
unzip anywhere, set `KOTLINC_HOME`. Verify: `kotlinc -version`.
Skip this if you build with Gradle/Android Studio instead.

### jadx + apktool
- jadx: release zip from the jadx GitHub repo; verify `jadx --version`.
- apktool: jar + wrapper script from the apktool site; verify
  `apktool --version`.

### zip + unzip (manual build script)
The manual `templates/build-apk.sh` shells out to `zip`/`unzip`.
Linux (Ubuntu/Debian): `sudo apt install zip unzip`.
Verify: `zip -v | head -1; unzip -v | head -1`.

### bundletool (AAB)
Download `bundletool-all.jar` from the bundletool GitHub releases.
Verify: `java -jar bundletool.jar version`.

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

- **Robolectric** (Phase 4): add the Robolectric + JUnit jars/deps to
  your test setup; run activity tests on the JVM with native graphics
  mode for screenshots.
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

Any failure here is a setup problem — fix it before Phase 1, and tell
the user plainly which layer is unavailable and what that limits.
