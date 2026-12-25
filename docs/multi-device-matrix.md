# Multi-device emulator matrix (API 26 / 34 / 36)

One API level passing proves the app launches on that Android version
only. The matrix is `[26, 34, 36]`:

- **API 26** — the old-device floor: old WebView behaviour, pre-scoped-
  storage assumptions, and `minSdk` mistakes surface here.
- **API 34** — the previous mainstream target: exported-component rules
  (API 31+), notification permission (API 33+), and scoped storage
  (API 30+) are all in force.
- **API 36** — the current target (`TARGET_SDK=36` is the build
  default): proves the app actually launches and behaves on the SDK it
  claims to target, not just on older versions.

(API 30 was dropped from the matrix: its scoped-storage behaviour is
covered by 34, and 36 matters more now that it is the default target.
Add 30 back locally if a scoped-storage regression is suspected.)

## Use it

1. Copy `templates/emulator-matrix.yml` to
   `.github/workflows/emulator-matrix.yml` in your test-lab repo
   (**private** if the APK is another developer's reference build —
   artifacts included; redact logcat before sharing it anywhere else).
2. Put the APK at `apk/app.apk`, set the `PKG`/`ACT` fallbacks (or pass
   them via workflow_dispatch inputs), and push.
3. Three jobs run in parallel — API 26, 34, 36 — each uploading its own
   `emulator-evidence-api<level>` artifact: screenshot, `ui.xml`,
   logcat tail, and an alive check (`pidof`).
4. `fail-fast: false` is deliberate: one API level crashing must not
   cancel the evidence from the other two.

## Gate behaviour

The alive check is a **gate**, not a note: if the process is not
running after launch on a level, that level's job **fails** — while its
evidence artifact still uploads (`if: always()`) so the crash logcat is
available. A green matrix with a dead process is a false pass; never
weaken the gate to get one. Fix the level that failed and re-run; the
other levels' evidence stands.

## Reading the results

- **Alive check empty / job red** = the process died after launch; read
  that level's logcat first.
- **Screenshot differs per level** = run
  `python3 scripts/diff_score.py screenshot-api36.png screenshot-api26.png`
  to turn "looks different" into a score. Aspect-ratio mismatch fails
  by default; add `--allow-resize` only if the difference is
  understood, and say so in the report.
- **Install fails on 26 only** = check `minSdk` and any API-gated
  manifest attributes; `scripts/inspect_apk.py` prints min/target SDK.
- **Install fails on 36 only** = check explicit `android:exported`
  declarations and other target-SDK-36 behaviour changes; an
  `exported: null` warning from `inspect_apk.py --json` is a prime
  suspect.
- **Untrusted reference APK:** prefer networking off on the emulator
  (airplane mode / Wi-Fi + data disabled) and keep the repo private.

## Cost note

Three matrix jobs ≈ 3× the Actions minutes of the single-level
`templates/emulator-test.yml`. Public repos: unlimited free minutes.
Private repos: 2,000 free minutes/month — use the matrix for release
candidates, the single level for iteration.
