# Changelog

## Unreleased
- `scripts/inspect_apk.py`: Phase 1 one-command APK inspection (pure
  stdlib binary-manifest parser; `--json` with documented schema in
  `docs/json-schema.md`, `--md` report mode).
- `scripts/diff_score.py`: Phase 6 screenshot similarity scoring with
  diff heatmap and `--min-score` CI gate.
- `scripts/install.sh`: one-command installer/updater; README Quick
  Start now uses it.
- `templates/emulator-matrix.yml` + `docs/multi-device-matrix.md`:
  API 26/30/34 emulator matrix.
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
