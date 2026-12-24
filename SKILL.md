---
name: re-apk-audit
description: "Portable workflow for any Muse agent running in its Linux environment (the user/dev OS does not matter): two entry routes: (1) reference route — reverse-engineer a user-supplied Android APK as reference/inspection and rebuild it feature-same look-different with original code/assets; (2) idea route — build a brand-new Android app from just the user's idea, no reference APK and no RE needed. Both routes build APK+AAB with or without Gradle, test on a GitHub Actions emulator (or local device/emulator), and audit with real screenshots. Use when a user sends an APK and wants a clone/rebuild, asks to RE/inspect an app, describes an app idea and wants it built from scratch, asks to build an Android APK/AAB, run an APK on an emulator, walk through app features/panels with screenshots, or compare a rebuild against a reference app and polish it."
---

# RE + APK Build + Emulator Test + Screenshot Audit

One pipeline, proven end-to-end on real projects (a proof app and a
30 MB reference editor rebuilt as an original app). This version is
written so **any Muse agent** can run it: no author-specific paths,
accounts, or personal rules are required. Where the author's setup is
mentioned, it is an example — substitute your own.

## Scope — where this runs

This skill runs **inside the agent's own Linux environment** (the Muse
VM). The user only supplies the reference APK and instructions; the agent
does RE, rebuild, APK/AAB build, emulator test, and audit on its Linux
system and delivers the final files. **The user/developer's own OS —
Windows, macOS, or phone — does not matter** and nothing needs to be
installed on their machine. All commands and templates assume Linux
(bash 4+, GNU tools); do not add macOS/Windows compatibility work.

Reply in the user's own language and style. Technical instructions in
this file are English; conversation follows the user.

## How this skill works (the whole pipeline)

Two entry routes, one pipeline:

```text
Route A (reference): user supplies an APK
  → Phase 1  RE inspection (report BEFORE building)
  → Phase 2  Reference walkthrough on emulator (see every feature)
Route B (idea): user describes an app idea, no APK, no RE
  → Phase 1' Idea spec: features, screens, design direction (approve on paper)
  → Phase 2' UI design samples shown to the user; build only the picked one
Both routes then continue:
  → Phase 3  Build the app (clean-room rebuild OR from-scratch) + APK/AAB
  → Phase 4  Fast local test layer (Robolectric, optional)
  → Phase 5  Emulator test (GitHub Actions or local)
  → Phase 6  Screenshot audit loop (diff → polish → re-proof)
  → Phase 7  Final device test (only with the user's go-ahead)
```

Route B rules: never invent scope silently — write the feature/screen spec
first, state limits up front (golden rule 3), show design samples before
coding, and audit the result against the approved spec/design exactly as
Route A audits against the reference screenshots.

Golden rules:

1. **Inspect/spec before building.** The Phase 1 report (Route A) or idea
   spec (Route B) comes first; build only after the user approves scope
   (unless they already said "build it").
2. **Clean-room only.** The reference is for feature/UX understanding.
   Never copy its code, fonts, stickers, images, name, or logo. Layout and
   UX patterns may be followed; every asset in the rebuild is original.
3. **Limits up front.** In the first reply, state exactly which parts
   cannot match (server features, branded assets, AI-art effects, big-game
   graphics/physics) instead of delivering less silently.
4. **Proof over claims.** Nothing is "done" until a real screenshot or
   test result shows it. A design mockup is direction only, never proof.
5. **99% feature target.** Aim to match every feature, panel, tool order,
   and workflow of the reference, verified panel-by-panel with emulator
   screenshots of both apps. The 1% that stays yours: original code,
   icons, assets, fonts, name/logo, and no ads/billing unless the user
   asks for them.
6. **Free tiers only** unless the user approves a paid service.

## Setup (once per agent Linux environment)

Read `references/setup.md` and verify every tool before Phase 1. Minimum:

| Tool | Used for | Required? |
|---|---|---|
| JDK 17 | Android builds | Yes |
| Android SDK build-tools (aapt, aapt2, d8, apksigner, zipalign) | Inspect + manual build | Yes |
| kotlinc (or Gradle/Android Studio) | Compile Kotlin | Yes (either route) |
| jadx | Decompile to readable Java | Yes |
| apktool | Manifest/resources decode | Yes |
| bundletool | Build/validate AAB | For AAB |
| adb | Emulator/device control | Yes |
| GitHub account + repo with Actions | Emulator device lab | If no local emulator/device |
| Robolectric | Fast local UI tests | Optional |
| REA CLI / Ghidra / Frida / mitmproxy | Deep RE evidence | Optional |

Configure your paths once in a config file (see
`templates/config.example.env`) and source it in every phase instead of
hard-coding paths. Never ask the user for tokens/passwords in chat; use
the platform's secure connection flow. Reference APKs from other
developers belong in a **private** repo only — never push them public.

**Public vs private test repo:** public = unlimited free Actions minutes
but everything pushed is visible; private = code/APK hidden, free minutes
limited (free plan: 2,000 min/month, one emulator run ≈ 3.5 min ≈ 500
tests). Ask the user before creating either.

## Phase 1 — RE inspection (report BEFORE building)

```bash
source ./config.env            # your paths: SDK, BT, JDK, work dirs
mkdir -p "$RE_DIR/<appname>"
sha256sum <app>.apk                      # record exactly what you inspected
"$BT/apksigner" verify --print-certs <app>.apk   # signer identity
"$BT/aapt" dump badging <app>.apk        # package, version, SDK, launchable activity
"$BT/aapt" dump permissions <app>.apk
"$BT/aapt" dump xmltree <app>.apk AndroidManifest.xml | grep -A2 exported
# Split packages (.apks/.apkm/.xapk): note base + each split separately;
# inspect the base APK and record which splits carry native libs/config.
apktool d <app>.apk -o "$RE_DIR/<appname>/apktool"
jadx -d "$RE_DIR/<appname>/jadx" <app>.apk   # target main packages, skip library code
# optional deep evidence: rea inspect-artifact <app>.apk --json
```

Inspection report to the user must cover, from evidence not guesses:

1. What the app is and does — feature list from manifest/resources/code.
2. Tech stack: native Java/Kotlin vs Flutter/React Native/Unity,
   min/target SDK, permissions, size, native `.so` libraries,
   obfuscation level, ad SDKs, billing, server dependence (endpoint
   names only, never credentials).
3. Screen/feature inventory: main screens/tabs, tools, export formats.
4. **Match feasibility:** what can reach the 99% target (usually
   editor/UI/logic features) and what cannot (their assets, server logic,
   big-game graphics/physics). Small/medium app = near-full feature set;
   big game = style + main gameplay only.
5. Effort estimate + scope. Default to the full feature set delivered
   step by step with proof, unless the user asks for an MVP.
6. The clean-room line, plainly: original code/assets/name, no copying.

Wait for the user's go-ahead after the report, unless they already said
build.

## Phase 2 — Reference feature walkthrough on emulator

Actually *see* the reference app, every feature, before judging
differences. On GitHub runners this is scripted only — no live hand
control; explain that simply if asked ("we tell it in advance: tap here,
take a screenshot").

- Push the reference APK as `apk/app.apk` to your **private** test repo
  (template: `templates/emulator-test.yml`), set workflow inputs
  package/activity to the reference app. Restore your app's defaults
  after.
- Per panel: `adb shell uiautomator dump`, parse bounds,
  `adb shell input tap x y`, sleep, `adb shell screencap`. Screenshot
  every major tab/panel (tools, effects, font list, color, export…).
  Dismiss first-run/ad dialogs best-effort; report honestly which panels
  were reached vs blocked. If a panel is missed, fix **only the missed
  panels** next run — never redo the whole walkthrough.
- Save shots as `ref-<panel>.png`, view them, and write a concrete
  difference list vs your app: layout, spacing, icon quality, typography,
  canvas area, panel organization, colors, selection handles, bottom
  bar, density/cleanliness.
- If the user wants a design mockup first, generate it, show it, state
  the mockup-vs-real gap, then build to it.

## Phase 3 — Rebuild + build APK/AAB

Stack guidance that keeps the build portable:

- **Gradle route** (normal machines): standard Android project, min SDK
  24, target 35. Use this when Gradle works.
- **Manual route** (no Gradle — e.g. restricted VMs where the Gradle
  daemon cannot run): compile with kotlinc, dex with d8, link with
  aapt2, align, sign with apksigner. Template:
  `templates/build-apk.sh` (parameterized; read it before running).
  Pure framework Views + custom Canvas, programmatic UI, single/few
  Kotlin files keeps dependencies near zero. The manifest needs a
  `package="..."` attribute for aapt2 manual linking.
- Own app name/package (e.g. `MyEditor` / `com.example.myeditor`) —
  never the reference app's name, package, or assets.
- AAB: aapt2 `--proto-format` → module `base/` (manifest, resources.pb,
  dex/classes.dex) → zip → `bundletool build-bundle` →
  `bundletool validate`.
- Static audit before delivery: signer, package, version, min/target
  SDK, launchable activity, permissions list. Keep the APK light —
  editor apps should be ~1–2 MB; large APKs fail on slow connections.

**Evidence pack (mandatory for every build PR/delivery):** badging
output, signature verification, emulator screenshot, `ui.xml` hierarchy
dump, logcat tail, and toolchain + dependency versions with hashes for
manual builds. No evidence pack = not done.

## Phase 4 — Robolectric fast layer (optional, local)

Run the activity on the JVM for every iteration: launch, screen text/UI,
click logic, crash check, screenshot render. It does **not** prove phone
performance, touch feel, camera/sensor, or GPU behavior. Bug loop =
reproduce in Robolectric → screenshot the problem → fix → re-run →
screenshot proof. Never blind-fix.

## Phase 5 — Emulator test (GitHub Actions or local)

- Template workflow: `templates/emulator-test.yml` — ubuntu-latest, KVM
  udev step, android-emulator-runner, API 34, Pixel 6, google_apis
  x86_64, headless swiftshader, animations off. Inputs: `package`,
  `activity`. Triggers: workflow_dispatch + push touching `apk/**`.
- Script: `adb install apk/app.apk`, launch, sleep, screencap
  `screenshot.png`, UI hierarchy dump `ui.xml`, logcat tail, process
  alive check. Artifacts: screenshot + ui + logcat. Install success is
  not launch proof — the first-screen screenshot + alive process are.
- Local alternative: Android Studio emulator or a real device over adb —
  same script steps, same artifacts.
- Limits to state: fresh phone every run, scripted taps only (no live
  control), the APK must be pushed to the repo to test on GitHub.
- Never print/store tokens; never send an Authorization header to
  redirect targets (signed log/artifact URLs) — only `api.github.com`.

## Phase 6 — Screenshot audit loop + polish

1. Reference shots (Phase 2) vs your shots (Phase 5), side by side.
2. Concrete difference list — specific, not "make it prettier":
   layout/spacing/icon/typography/canvas size/panel order/colors/
   handles/density. Judge by ease in hand + closeness to reference.
3. Polish pass in code (original design/assets; UX patterns may follow
   the reference). Bump versionCode/versionName. Don't break features.
4. Re-run the fast layer + emulator, new screenshot proof, show the user
   both screenshots + what changed + honest remaining gaps.
5. Repeat until the user verdicts. Verdict pending = do not start the
   next update unasked. Fix only what is wrong — a missed panel or a bug
   gets a targeted fix, never an A–Z redo.

**Bug report format (every bug, every time):** severity
(blocker/major/minor), exact reproduce steps, expected vs actual,
evidence (screenshot/logcat), fix commit, retest result. A bug without
reproduce steps is not yet a bug report. Template:
`templates/bug-report.md`.

## Phase 7 — Final device test (only when the user says)

Real-device testing touches the user's phone, so it runs only on their
go-ahead, under conditions they set: tell them before any screenshot/tap
brings the app to front, test only when they are free, and they can stop
anytime (e.g. Wireless Debugging off = connection ends). Install, launch,
screenshot, logcat; report proof. Never expose ADB publicly. If the
relay/route has not been tested against their phone yet, say so plainly.

## Delivery format

- APK + AAB as direct files to the user, not just download links.
  Re-send the latest version on request without argument.
- Real emulator screenshot proof with the delivery.
- Feature checklist: done vs partial/missing — honest, no claiming
  features that don't work. Template: `templates/audit-report.md`.
- Limits list (fixed canvas size, missing tools, not phone-tested…).
- Short, direct updates in the user's language; structured reports for
  formal requests.

## Master checklist (APK received → clone delivered)

1. [ ] Upfront limits stated in the first reply.
2. [ ] Extract; aapt badging/permissions.
3. [ ] apktool + jadx; feature inventory; stack/obfuscation/ads/server.
4. [ ] Inspection report; wait for go-ahead (unless already given).
5. [ ] Reference walkthrough screenshots, every panel (missed = targeted
       re-run only).
6. [ ] Clean-room rebuild; original code/icons/assets/name; no ads.
7. [ ] APK + AAB built; static audit; evidence pack complete.
8. [ ] Fast layer + emulator test; screenshot/ui.xml/logcat artifacts.
9. [ ] Side-by-side audit; difference list; polish; re-proof.
10. [ ] Bug reports in format (severity/reproduce/evidence/retest).
11. [ ] Final device test only on user's go-ahead.
12. [ ] Delivery: files + proof + checklist + honest limits.

## UI/UX audit checklist (before delivery)

- Clean, minimal, professional: generous spacing, no clutter, obvious
  navigation, premium feel.
- No emoji in app UI (buttons, tabs, labels, dialogs) — original drawn/
  generated icons only, never the reference app's icons. (Emoji as user
  content, e.g. a sticker the user places, is content, not UI.)
- Every button/panel from the reference accounted for: present, or listed
  as a gap with a reason.
- Text readable at phone size; touch targets comfortable; selection/drag
  smooth; no dead buttons.

## References

- `references/setup.md` — tool install + verification in the agent's Linux environment.
- `references/commands.md` — command snippets for every phase.
- `templates/config.example.env` — paths/config template.
- `templates/build-apk.sh` — manual no-Gradle build template.
- `templates/emulator-test.yml` — GitHub Actions emulator workflow.
- `templates/audit-report.md` — delivery/audit report template.
- `templates/bug-report.md` — bug report template.
- `examples/sample-audit-report.md` — filled-in evidence-pack example.
- `docs/troubleshooting.md` — emulator/signing/build/Actions fixes; check here before retrying a failed phase.

## Scripts (use these first — do not hand-roll)

Runnable helpers in `scripts/`, tested on real APKs/screenshots:

- **Phase 1 inspection, one command:**
  `python3 scripts/inspect_apk.py <app.apk>` — package, version,
  min/target SDK, permissions, exported components, native ABIs, dex,
  `resources.arsc` compression, signing entries, SHA-256. Pure stdlib
  (parses binary AndroidManifest.xml itself; no aapt needed).
  `--md` for a report-ready Markdown block, `--json` for
  machine-readable output (schema: `docs/json-schema.md`) so another
  agent can parse it. Inferred exports (`exported_source:
  inferred-from-intent-filter`) are audit findings — call them out.
- **Phase 6 diff scoring:**
  `python3 scripts/diff_score.py reference.png rebuild.png --diff-out diff.png`
  — similarity score /100, changed-pixel %, diff heatmap. Report the
  score per panel in the audit; "looks close" without a number is not
  evidence. `--min-score` gates CI. Requires Pillow.
- **One-command install:** `scripts/install.sh` (see README Quick
  Start); re-running it updates an existing install.

## Templates added for hardening

- `templates/emulator-matrix.yml` — API 26/30/34 matrix workflow
  (docs: `docs/multi-device-matrix.md`). Use for release candidates;
  single-level `emulator-test.yml` for iteration.
- `templates/CrashHandler.kt` — in-app crash log screen for rebuilds
  (docs: `docs/crash-handler.md`). Include it so a user's
  "keep stopping" report comes back with a stack trace. Install
  success is not launch proof — this is how device crashes get proven.
