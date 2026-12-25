# Changelog

## Unreleased
### Audit hardening (F-01 – F-15, Y-01 – Y-03)
- F-01: `inspect_apk.py` bounded processing — caps on input size, zip
  entry count, manifest/string-pool size, and list output; over-cap
  APKs are rejected (exit `2`, no partial JSON).
- F-02: `--json` output carries `schema_version`; schema documented in
  `docs/json-schema.md` with additive-only stability rules.
- F-03: `signing.verified` is `false` unless `apksigner verify`
  actually ran and succeeded — signing-entry/block presence is
  inventoried, never presented as verification.
- F-04: unknown exported state (e.g. intent-filter, no
  `android:exported`, target SDK ≥ 31) reports `exported: null` plus a
  `warnings` entry instead of a guessed value.
- F-05: duplicate zip entries are reported (`duplicate_entries` +
  warning) instead of silently trusting one copy.
- F-06: new `warnings` field surfaces audit findings (unspecified
  exports, duplicates, capped listings) in machine-readable form.
- F-07: untrusted-APK guidance in `SKILL.md` + `references/commands.md`
  — isolated workdir, no secrets in env, emulator network-off option,
  unzip path-traversal guard, logcat redaction before upload,
  jadx/apktool parser risk, never execute an unknown APK on the host,
  private repo for artifacts. README gained a Security section.
- F-08: `diff_score.py` aspect-ratio mismatch fails by default;
  stretching only via explicit `--allow-resize`; `--max-pixels`
  decompression-bomb guard. `--min-score` gate documented
  (exit `1` below, `2` on error).
- F-09: emulator alive check is a gate — dead process/missing
  screenshot fails the job while evidence artifacts still upload.
- F-10: crash-handler docs — `exported="false"` log screen, no upload,
  review/redact traces before sharing, bounded log size.
- F-11: installer docs — inspect-before-run alternative to
  `curl | bash`, plus pin-to-a-reviewed-commit guidance in README.
- F-12: README Tests & CI section — emulator templates as the CI gate,
  local script smoke checks.
- F-13: troubleshooting for exit-`2` rejections, `exported: null`,
  duplicate entries, `signing.verified: false`, diff size mismatch,
  red-but-artifacts-uploaded emulator jobs, and logcat privacy.
- F-14: evidence pack now requires redacted logcat and tool versions
  checked against `tools.lock`.
- F-15: README 99% claims softened to target language (badge, typing
  banner, pipeline, metrics, features); Robolectric marked
  experimental with minimal setup guidance; tool versions pinned in
  `references/setup.md` + `tools.lock` (hashes `TODO-verify` until
  checked against upstream — none invented).
- Y-01: `TARGET_SDK=36` is the documented build default (Gradle +
  manual route; `platforms;android-36` in setup).
- Y-02: emulator matrix is now API `[26, 34, 36]`
  (`docs/multi-device-matrix.md`, README, SKILL.md).
- Y-03: `tools.lock` pins jadx, apktool, kotlinc, and bundletool
  (version + URL; `sha256=TODO-verify` where unverified).

- `scripts/inspect_apk.py`: Phase 1 one-command APK inspection (pure
  stdlib binary-manifest parser; `--json` with documented schema in
  `docs/json-schema.md`, `--md` report mode).
- `scripts/diff_score.py`: Phase 6 screenshot similarity scoring with
  diff heatmap and `--min-score` CI gate.
- `scripts/install.sh`: one-command installer/updater; README Quick
  Start now uses it.
- `templates/emulator-matrix.yml` + `docs/multi-device-matrix.md`:
  API 26/34/36 emulator matrix.
- `templates/CrashHandler.kt` + `docs/crash-handler.md`: in-app crash
  log screen for rebuilds.
- README: live star/fork/commit/issue badges, contents index, examples
  and troubleshooting links, star-history chart.
- Added issue templates, pull-request template, `examples/` with a
  filled-in sample audit report, and `docs/troubleshooting.md`.

## 2026-12-19 — Portable v2
- Portable templates: config, no-Gradle build script, emulator
  workflow, audit/bug report templates.

## 2026-12-17 — Initial release
- RE inspection, clean-room rebuild, APK+AAB build, GitHub emulator
  screenshot audit workflow.
