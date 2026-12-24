# Sample audit report — PosterLab v1.2 (proof run)

> Filled-in example using the real proof run documented in the README.
> Your run produces the same structure via `templates/audit-report.md`.

## Verdict
APPROVE — rebuild runs on the GitHub emulator, every major panel
screenshotted, differences listed below.

## Evidence pack
- [x] Badging (package, version, min/target SDK, launchable activity)
- [x] Signature verification output
- [x] Emulator screenshots, every major panel
- [x] ui.xml hierarchy dump
- [x] Logcat tail (no fatal crashes)
- [x] Toolchain versions (manual kotlinc → d8 → aapt2 → zipalign → apksigner)

## Numbers
| Metric | Result |
|---|---|
| Reference APK inspected | 30 MB, native Java, 100+ fonts, 400+ stickers |
| Rebuild size | **1.5 MB** APK + AAB |
| Emulator test run | ~3.5 min, install → launch → screenshot proof |
| Ads / billing | None — everything unlocked |

## Honest limits
Original code, icons, name and assets — not a copy. Server-backed or
branded-asset features of a reference cannot be matched and are stated
before building, never discovered after. Emulator proof is not a
physical-device test; final device test is its own phase.
