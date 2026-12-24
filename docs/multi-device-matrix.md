# Multi-device emulator matrix (API 26 / 30 / 34)

One API level passing proves the app launches on that Android version
only. Exported-component rules (API 31+), notification permission
(API 33+), scoped storage (API 30+) and old-WebView behaviour (API 26)
all break apps that looked fine on a single emulator.

## Use it

1. Copy `templates/emulator-matrix.yml` to
   `.github/workflows/emulator-matrix.yml` in your test-lab repo
   (private if the APK is another developer's reference build).
2. Put the APK at `apk/app.apk`, set the `PKG`/`ACT` fallbacks (or pass
   them via workflow_dispatch inputs), and push.
3. Three jobs run in parallel — API 26, 30, 34 — each uploading its own
   `emulator-evidence-api<level>` artifact: screenshot, `ui.xml`,
   logcat tail, and an alive check (`pidof`).
4. `fail-fast: false` is deliberate: one API level crashing must not
   cancel the evidence from the other two.

## Reading the results

- **Alive check empty** = the process died after launch; read that
  level's logcat first.
- **Screenshot differs per level** = run
  `python3 scripts/diff_score.py screenshot-api34.png screenshot-api26.png`
  to turn "looks different" into a score.
- **Install fails on 26 only** = check `minSdk` and any API-gated
  manifest attributes; `scripts/inspect_apk.py` prints min/target SDK.

## Cost note

Three matrix jobs ≈ 3× the Actions minutes of the single-level
`templates/emulator-test.yml`. Public repos: unlimited free minutes.
Private repos: 2,000 free minutes/month — use the matrix for release
candidates, the single level for iteration.
