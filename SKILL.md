---
name: re-apk-audit
description: "Merged workflow beb asked for 2026-12-18: reverse-engineer a user-supplied APK/app as reference/inspection, rebuild it feature-same look-different with own code/assets, build APK+AAB without Gradle, test on GitHub Actions emulator, and audit with real screenshots side-by-side. Use when beb sends an APK and wants a clone/rebuild, asks to RE/inspect an app, build an Android APK/AAB here, run an APK on the GitHub emulator, walk through app features/panels with screenshots, or compare our app vs a reference app and polish. Triggers (Banglish): 'reverse engineering kore banaw', 'feature same dekhte alada', 'github emulator e chalaw', 'ss diye audit koro', 'apk banaw', '90% match'."
---

# RE + APK Build + GitHub Emulator + Screenshot Audit (merged skill)

One pipeline, proven end-to-end on 2026-12-17/18 with HelloBeb (proof app)
and PixelLab → PosterLab (reference clone). Follow the phases in order.
Reply in **the user's own language and style** — je language e user kotha
bolbe, sei language ei reply. For beb specifically: **Banglish**, call him
**beb** (never "babe"), use **tumi** form (never "tui" unless unlock mode
is explicitly on). Skill er instructions English e lekha thakleo reply
user er language ei hobe.

## Portability / prerequisites (read first if you are not beb)

This skill was proven on the author's machine, so several paths and rules
are his defaults, not universal facts. Before running it elsewhere:

- **Paths are defaults, not requirements.** `~/workspace/tools/...`,
  `~/workspace/apps/...`, `~/workspace/re/...` and the private
  `android-test-lab` repo are the author's layout. Map every path to your
  own machine/repo before the first command; do not create his folders
  blindly.
- **Tools are not bundled in this repo.** You need your own Android SDK
  build-tools (aapt/aapt2/d8/apksigner/zipalign), JDK 17 for builds,
  kotlinc, jadx, apktool, bundletool, and a GitHub Actions emulator
  workflow in a repo you control. Robolectric (Phase 4) and the REA CLI /
  Ghidra stack (Phase 1) are optional layers — the pipeline still works
  with jadx + apktool + aapt alone, with thinner evidence.
- **`reverse-engineer-anything` is a separate skill**, not included here.
  If it is not installed, follow the Phase 1 inspection steps directly.
- **Personal rules stay personal.** The beb-specific rules below (reply
  language, blocked-work list, work-profile final test, UI taste) are the
  author's standing instructions. Other users: replace them with your own
  rules instead of inheriting his.

## First-time setup (skill install er por, beb's instructions 2026-12-18)

When this skill is first given to a user, before any emulator test:

1. **GitHub login:** ask the user to log in / connect their GitHub
   account so the agent can use a repo on their account for the GitHub
   emulator. Never ask for a token/password in chat — use the secure
   connection flow only.
2. **Ask public or private repo** for the emulator test lab, explaining
   the trade-off plainly before creating anything:
   - **Public repo:** GitHub Actions minutes are **unlimited/free** —
     emulator tests er kono limit nai. But code/APK ja push hobe sobai
     dekhte parbe.
   - **Private repo:** code/APK lukano thakbe, but free Actions minutes
     limited (free plan e month e 2000 minute; ek emulator run ~4
     minute, mane month e pray 500 test).
   Create the repo only after the user picks. Reference APKs from other
   developers: private repo tei rakha uchit, public e tulle sobai peye
   jabe — ei kotha user ke agei bolo.
3. **UI/UX standard (beb's taste, follow exactly):** app hobe **minimal,
   clean, professional look** — jemon ta beb bolse: clean spacing, no
   clutter, user friendly, premium feel. UI te emoji na, sudhu nijer
   generate/draw kora icon. Design generate kore age dekhaw, tarpor oi
   onujayi banaw, sheshe real emulator screenshot diye proof dew.

## Hard rules (never break)

- **Own code, own assets, own name/logo.** Reference app is for inspection
  and feature understanding only. Never copy its code, fonts, stickers,
  images, name, or logo into our build. Layout/UX patterns are fine.
- **Ads/billing excluded** in our rebuild: all features free/unlocked.
- **Blocked work — decline concisely, suggest another topic, do not
  re-delegate or work around:** all TgDrive code work, StreamFlexy browse
  screens, dedicated MovieBox-only client, any Android RAT, SMS/OTP
  bomber, AI-label-removal tools, animal porn, fake Netflix/CapCut prank
  page, finding/cold-DMing small private Instagram accounts.
- **No paid services, no paid dependencies.** Free tiers only.
- **Never claim done until verified** with a real screenshot/test result.
  Builds here are not device-tested unless the work-profile final test ran;
  say limits plainly.
- **Design mockup honesty:** an AI-generated design image is *direction
  only*. The real emulator screenshot is the proof. Never present a mockup
  as the app, and tell beb before building which parts of a mockup cannot
  match exactly (e.g. AI text-effect painting).
- **Upfront limits:** before any build, in the first reply, state exactly
  which parts are blocked/cannot match. Beb's rule after StreamFlexy.
- **No unsolicited work.** Only run this pipeline when beb asks.
- **Clean, minimal, user-friendly UI (beb's rule 2026-12-18):** every app
  built with this skill must be clean and minimal — generous spacing, no
  clutter, obvious navigation, professional feel like the reference app.
  **No emoji anywhere in the app UI** (buttons, tabs, labels, dialogs).
  Use icons only, and icons must be **our own generated/drawn icons**
  (custom vector drawables drawn in code or generated icon artwork),
  never emoji glyphs and never the reference app's copied icons.
  (Emoji as user content, e.g. an emoji sticker pack the user places on
  a canvas, is content, not UI — that stays allowed.)
- **99% copy target (beb's rule 2026-12-18):** when rebuilding a
  reverse-engineered app, try to copy it **99%** — every feature, panel,
  tool order, workflow and UX behaviour of the reference app, verified
  panel-by-panel with emulator screenshots of both apps. The 1% that
  stays ours: own code, own generated icons/assets/fonts, own name/logo,
  no ads/billing. State upfront which specific parts cannot reach 99%
  (server features, branded assets, AI-art effects) instead of silently
  delivering less.
- User-supplied reference APKs go **only** to the private test repo,
  never anywhere public.

## Environment facts (verified 2026-12-17/18, do not re-litigate)

- VM: Linux x86_64, 4 CPU, ~7.8 GiB RAM (often <1 GiB available),
  **no /dev/kvm, no Docker/Podman, no /dev/binder, no /dev/ashmem.**
  Redroid, Waydroid, android-appliance,
  google/android-emulator-container-scripts, droiddriver **cannot run
  here**. Do not reinstall or re-investigate them unasked.
- Local official emulator: software boot works only with
  `ANDROID_I_WANT_MY_TCG=yes -accel off -gpu swiftshader_indirect`
  (boot ~5m32s, install ~3m45s, System UI ANR, guest forced 1536 MB).
  **Beb ordered it uninstalled 2026-12-17 (~5.6 GB freed). Do not
  reinstall unasked.** SDK build parts were kept.
- **Gradle cannot run here:** the VM proxy intercepts the Gradle daemon's
  loopback TCP (`Unexpected type tag 109`). Do not retry Gradle. Use the
  manual SDK pipeline (Phase 3) — same tools Gradle uses.
- Testing split beb fixed 2026-12-18: **regular test = GitHub Actions
  emulator; final test = his phone's work profile** (Phase 7). Daily
  fast layer = Robolectric (Phase 4).

## Phase 1 — RE inspection (report BEFORE building)

If the separate `reverse-engineer-anything` skill is installed, read its
`SKILL.md` first; if not, follow the inspection steps below directly. Then:

```bash
source ~/workspace/tools/rea-env.sh   # JAVA_HOME, Ghidra, JADX MCP jar, Kuna, PATH
mkdir -p ~/workspace/re/<appname>     # extract supplied zip/apk here
SDK=~/workspace/tools/android-sdk; BT=$SDK/build-tools/35.0.0
$BT/aapt dump badging <app>.apk       # package, version, sdk, launchable activity
$BT/aapt dump permissions <app>.apk
apktool d <app>.apk -o ~/workspace/re/<appname>/apktool   # manifest/resources
jadx -d ~/workspace/re/<appname>/jadx <app>.apk          # decompile; target main packages, skip library code
rea inspect-artifact <app>.apk --json                    # optional REA evidence
```

Installed free stack (paid IDA/Hopper/JEB skipped at beb's word):
REA CLI 7.1.0, JDK 25 (REA) + JDK 17 (Android builds), Ghidra 12.2,
Kuna 1.1000, JADX 1.5.7, Apktool 3.0.3, ADB, Rizin, Frida, mitmproxy,
pwntools, objection, WABT, ilspycmd. MCP is not registered in Muse —
use `rea` CLI + skill.

Inspection report to beb (Banglish) must cover:

1. App ta ki, ki kaj kore — feature list from manifest/resources/code
   evidence, not guesses.
2. Tech stack: language/engine (native Java/Kotlin vs Flutter/RN/Unity),
   min/target SDK, permissions, size, native .so, obfuscation level,
   ad SDKs, billing, network/server dependence (endpoint names only).
3. Screen/feature inventory: main screens/tabs, tools, export formats.
4. **Match feasibility:** konta 99% copy target e pouchabe (usually editor/UI/logic
   features), konta hobe na (their assets, server logic, big-game
   graphics/physics). Small/medium app = pray hubuhu feature; big game =
   style + main gameplay only.
5. Effort estimate + scope. Note: beb rejected MVP-only for PosterLab
   ("full taw banaw") — default to full feature set, delivered step by
   step with proof, unless he says otherwise.
6. Legal line, plainly: nijer code/asset/nam, copy na.

**Wait for beb's go-ahead after the report** unless he already said build.

## Phase 2 — Reference feature walkthrough on GitHub emulator

Beb wants us to actually *see* the reference app, every feature, before
judging difference ("sob feature chalaw", "ss diye audit"). Scripted
only — no live hand control on GitHub runners. Explain that simply if
asked: age theke bole dite hoy "ekhane tap koro, screenshot naw".

- Push reference APK as `apk/app.apk` to the **private** repo
  `alamin-sarkar-diganto/android-test-lab`, set workflow inputs
  package/activity to the reference app. Restore our app's defaults after.
- Workflow script sequence per panel: `adb shell uiautomator dump`,
  parse bounds, `adb shell input tap x y`, sleep, `screencap`. Screenshot
  every major tab/panel (Text, Background, Sticker, Shape, Draw,
  Effects, font list, color, export…). Dismiss first-run/ad dialogs
  best-effort; report honestly which panels were reached vs blocked.
- Save shots as `~/workspace/apps/<ourapp>/ref-<panel>.png`, view them,
  and make a concrete difference list vs our app: layout, spacing, icon
  quality, typography, canvas area, panel organization, colors,
  selection handles, bottom bar, density/cleanliness.
- If beb asks for a design mockup first ("polish er ui generate koro"),
  generate it, show it, state the mockup-vs-real gap, then build to it.

## Phase 3 — Build APK + AAB (manual pipeline, no Gradle)

Paths: SDK `~/workspace/tools/android-sdk`, JDK17
`~/workspace/tools/jdk17`, kotlinc `~/workspace/tools/kotlinc`
(2.0.21), debug keystore `~/workspace/tools/keystores/debug.keystore`
(alias androiddebugkey), bundletool `~/workspace/tools/bundletool.jar`.
Reference implementations: `~/workspace/apps/hello-beb` (minimal proof),
`~/workspace/apps/posterlab` (full editor; `build.sh` is the template).

Stack guidance: **pure framework Views + custom Canvas, programmatic UI**,
single/few Kotlin files. No AndroidX/Compose unless the dependency is
already in `~/workspace/tools/maven-repo` (Maven/Gradle network is
proxy-blocked; deps were prefetched with curl). Min SDK 24, target 35.
Manifest needs `package="..."` attribute for aapt2 manual linking.
Own app name/package (e.g. PosterLab / com.alamin.posterlab).

```bash
export JAVA_HOME=$HOME/workspace/tools/jdk17; export PATH=$JAVA_HOME/bin:$PATH
SDK=$HOME/workspace/tools/android-sdk; BT=$SDK/build-tools/35.0.0
AJ=$SDK/platforms/android-35/android.jar
APP=$HOME/workspace/apps/<app>; B=$APP/build; mkdir -p $B/classes $B/dex
$HOME/workspace/tools/kotlinc/bin/kotlinc $APP/app/src/main/java/<pkg>/MainActivity.kt -cp $AJ -d $B/classes.jar
$BT/d8 --lib $AJ --min-api 24 --output $B/dex $B/classes.jar $HOME/workspace/tools/kotlinc/lib/kotlin-stdlib.jar
$BT/aapt2 link -o $B/base-unsigned.apk -I $AJ --manifest $APP/app/src/main/AndroidManifest.xml \
  -A $APP/app/src/main/assets --min-sdk-version 24 --target-sdk-version 35 \
  --version-code <n> --version-name <x.y>
cd $B/dex && zip -q $B/base-unsigned.apk classes.dex
$BT/zipalign -f 4 $B/base-unsigned.apk $B/aligned.apk
$BT/apksigner sign --ks $HOME/workspace/tools/keystores/debug.keystore \
  --ks-pass pass:android --key-pass pass:android --out $B/<App>.apk $B/aligned.apk
$BT/apksigner verify $B/<App>.apk && echo SIGN_OK
$BT/aapt dump badging $B/<App>.apk | head -3
```

AAB: `aapt2 link --proto-format` → module `base/manifest/AndroidManifest.xml`
+ `base/resources.pb` + `base/dex/classes.dex` → zip `base.zip` →
`java -jar ~/workspace/tools/bundletool.jar build-bundle --modules=base.zip
--output=<App>.aab` → `bundletool validate`. (HelloBeb proof:
APK 685 KB, AAB 675 KB, both verified.)

Static audit before delivery: signer, package, version, min/target SDK,
launchable activity, permissions list. Keep APK light — beb's download
failed at 73 MB, worked at 37 MB; editor apps should be ~1–2 MB.

## Phase 4 — Robolectric daily layer (fast, local)

```bash
~/workspace/tools/run-android-test.sh <app-dir> <test-java> <test-class> <shot-png>
# e.g. ~/workspace/apps/hello-beb robo-test/.../MainActivityTest.java \
#      com.alamin.hellobeb.MainActivityTest ~/workspace/apps/hello-beb/robolectric-shot.png
```

Robolectric 4.14.1 + JUnit 4.13.2, `@GraphicsMode(NATIVE)`, offline deps
in `~/workspace/tools/maven-repo` + `~/workspace/tools/android-all/`,
heap `-Xmx768m`. Proves: activity launch, screen text/UI, click logic,
crash, screenshot render. Does **not** prove phone performance, touch
feel, camera/sensor, GPU. Use for every iteration; bug loop = reproduce
in Robolectric → screenshot problem → fix → re-run → screenshot proof.
Never blind-fix.

## Phase 5 — GitHub Actions emulator test (regular test)

- Private repo: **https://github.com/alamin-sarkar-diganto/android-test-lab**
  (free plan; private = 2000 min/month, one run ~3.5 min ≈ 500 tests).
- Workflow `.github/workflows/emulator-test.yml`: ubuntu-latest, KVM
  udev step, reactivecircus/android-emulator-runner, API 34, Pixel 6,
  google_apis x86_64, headless swiftshader, animations off. Inputs:
  `package`, `activity` (defaults = current app). Trigger:
  workflow_dispatch + push touching `apk/**` or the workflow.
- Script: `adb install apk/app.apk`, launch, sleep, screencap
  `screenshot.png`, UI hierarchy dump `ui.xml`, logcat tail, process
  alive check. Artifacts: screenshot + ui + logcat.
- Access: read `~/workspace/custom-connectors/custom.github/CONNECTOR.md`
  first; helper `python3 ~/workspace/custom-connectors/custom.github/bin/github.py`
  (whoami / list-repos / get-repo / create-repo / get-file / put-file).
  Login `alamin-sarkar-diganto`. Helper does not cover Actions runs —
  extend a copy of its surrogate pattern
  (`/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`)
  for Actions API (list runs, dispatch, artifacts). Never print/store
  the token; never send Authorization to redirect targets (signed log/
  artifact URLs) — only `api.github.com`.
- Future test = push new `apk/app.apk` (+ inputs if package changed),
  wait ~3–4 min, download screenshot artifact to
  `~/workspace/apps/<app>/github-emulator-shot.png`, view it, report.
- Limits to state: fresh phone every run, scripted taps only (no live
  control), APK must be pushed to the repo to test.

## Phase 6 — Screenshot audit loop + polish

1. Reference shots (Phase 2) vs our shots (Phase 5), side by side.
2. Concrete difference list — specific, not "aro sundor koro":
   layout/spacing/icon/typography/canvas size/panel order/colors/
   handles/density. Beb judges by ease in hand + closeness to reference;
   "clean + professional" means consistent spacing, no clutter, pro
   panel organization, smooth selection/drag.
3. Polish pass in code (own design/assets; UX patterns may follow
   reference). Bump versionCode/versionName. Don't break features.
4. Re-run Robolectric + GitHub emulator, new screenshot proof, show beb
   both screenshots + what changed + honest remaining gaps.
5. Repeat until beb verdicts. His verdict pending = do not start the
   next update unasked.

## Phase 7 — Final test: beb's work profile (only when he says)

His fixed split (2026-12-18): regular = GitHub, final = work profile.
Work profile is already open on his phone; test apps install there so
his main profile stays untouched.

Conditions he was promised — keep them exactly:
- He keeps using the phone normally (Messenger/Insta minimize fine);
  screen does not freeze.
- Test app comes to front only for a 2–3 s screenshot/tap, and only
  after telling him in chat first and he says ready.
- Tests only when he is free / net is good (APK transfer is the slow
  part on slow internet; ADB commands are tiny).
- He can stop anytime: Wireless Debugging off = connection ends.
- Route prepared: Tailscale (VM already joined/approved) +
  `~/workspace/tools/adb-tailscale/connect_forward.py` forwards a local
  port through the runtime proxy's Tailscale selector (port 3130) to the
  phone's 100.x address; runbook `~/workspace/tools/adb-tailscale/README.md`
  — read it before pairing. Direct networking cannot reach the tailnet;
  pairing codes expire fast, so ask for a fresh pairing screenshot +
  main Wireless-debugging IP:port only when ready to pair immediately.
  Relay was locally tested, not yet against his phone — say so.
- Install into work profile user, launch, screenshot, logcat; report
  proof. Never expose ADB publicly.

## Delivery format

- APK + AAB as **direct files in chat** (sandbox links), not download
  links. Latest version re-sent on request without argument.
- Real emulator screenshot proof with the delivery.
- Feature checklist: done vs partial/missing — honest, no claiming
  features that don't work.
- Limits list (e.g. fixed canvas size, missing tools, not phone-tested).
- Banglish, beb, tumi form. Short direct bursts match his style;
  formal English mission briefs get structured reports (still Banglish
  unless he insists otherwise).

## Master checklist (APK received → clone delivered)

1. [ ] Confirm not blocked; upfront limits in first reply.
2. [ ] Extract to `~/workspace/re/<app>/`; aapt badging/permissions.
3. [ ] apktool + jadx; feature inventory; stack/obfuscation/ads/server.
4. [ ] Inspection report to beb; wait for go-ahead (unless already given).
5. [ ] Reference walkthrough on GitHub emulator; screenshot every panel.
6. [ ] Difference/design direction agreed (mockup optional, gap stated).
7. [ ] Build own app: framework Views, own name/assets, full features,
       no ads/billing. Manual pipeline APK + AAB, sign + audit.
8. [ ] Robolectric test + screenshot; fix loop with proof.
9. [ ] GitHub emulator run; screenshot artifact; view and verify.
10. [ ] Side-by-side audit vs reference; polish; bump version; re-run.
11. [ ] Deliver APK+AAB direct + screenshot + honest limits.
12. [ ] Final work-profile test only when beb says; conditions above.
13. [ ] Await verdict; no next update unasked.

## Reference

- `references/commands.md` — copy-paste command snippets for each phase.
- Proven cases: HelloBeb (build+Robolectric+GitHub proof, 2026-12-17),
  PixelLab 2.2.3 → PosterLab v1.0/v1.1 (RE report → full editor →
  design-mockup polish → GitHub screenshot audit, 2026-12-18).

## UX Audit Checklist (before delivery)

Screenshot audit must check real UX, not only "app alive":
- Spacing: no excessive gap between tool rows, panel, and bottom tabs.
- Selection handles: clean — 4 corner + rotate only, no edge-midpoint dots.
- Panel behavior: tool panel draggable up/down (bottom sheet, snap points), canvas resizes.
- Thumb reach: main tools at bottom, large labeled icons, easy to see.
- Steppers: every slider has +/− buttons with step preset (1/5/10).
- Side-by-side compare with reference screenshots; list differences honestly before APK delivery.
