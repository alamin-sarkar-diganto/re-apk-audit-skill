# Troubleshooting

## Emulator run never starts / no KVM
GitHub-hosted runners provide KVM on Linux images. If the workflow
hangs at boot, check the runner is `ubuntu-latest` (not Windows/macOS)
and the API level in `templates/emulator-test.yml` matches an installed
system image.

## Actions minutes running out
Public test repos get unlimited free minutes; private repos get 2,000
free minutes/month (~500 emulator runs at ~4 min each). Reference APKs
from other developers belong in a **private** repo — budget runs there.

## apksigner / zipalign errors
Order matters: `zipalign` first, then `apksigner sign`, then
`apksigner verify`. Signing before aligning invalidates the signature.
Check `templates/build-apk.sh` for the proven order.

## aapt2 resource errors
Usually a missing `resources.arsc` entry or a drawable referenced but
not generated. Re-run the resource compile step and read the first
error, not the last — later errors are usually cascades.

## Screenshot shows a blank / black panel
The app may still be rendering, or the panel needs a permission. Add a
short wait after each scripted tap and check the logcat tail for fatal
exceptions before claiming the panel works.

## "It installed but crashes on launch"
Verify badging (launchable activity), signature, and native-library
list against expectations, then read the crash from logcat. An install
success is not a launch proof — screenshot the first screen.

## inspect_apk.py exits 2 / no JSON
The APK is unreadable, is not an APK, or exceeded a bounded-processing
cap (input size, entry count, manifest/string-pool size). There is no
partial JSON by design. Check the file is a complete APK (not a split
bundle — inspect `base.apk`), record its size/SHA-256, and report the
rejection plainly instead of retrying in a loop. A jadx/apktool crash
or hang on the same file is likewise a finding: parsers are an attack
surface on untrusted APKs — run them with a timeout in an isolated
workdir, on the pinned versions in `tools.lock`.

## `exported: null`, duplicate entries, `signing.verified: false`
All three are expected outputs, not tool bugs (see
`docs/json-schema.md`): unknown exported state (e.g. intent-filter with
no `android:exported` at target SDK ≥ 31) is reported as `null` plus a
warning instead of guessed; duplicate zip entries are listed because
which copy gets read is ambiguous; and `signing.verified` is `false`
unless `apksigner verify` actually ran and succeeded — signing-entry
presence alone is not verification, and never supports a signer claim.

## diff_score.py refuses different-shaped screenshots
Aspect-ratio mismatch fails by default (exit `2`) so a stretched
comparison never passes silently. If the difference is understood
(e.g. emulator density),
re-run with `--allow-resize` and state that in the audit — a resized
score is weaker evidence. `--min-score` exits `1` below the score,
`2` on error.

## Emulator job is red but artifacts uploaded
That is the gate working: the process was not alive after launch (or
the screenshot was missing), so the job failed, while evidence still
uploaded for diagnosis. Read that level's logcat artifact, fix, and
re-run. Do not weaken the alive-check gate to get a green run.

## Build fails after TARGET_SDK moved to 36
`TARGET_SDK=36` is the default; it needs the `platforms;android-36`
SDK package (and build-tools 36.0.0, see `references/setup.md`).
Install it with `sdkmanager`, or set `TARGET_SDK` explicitly to an
older value only for a documented compatibility reason — and record
the actual target in the evidence pack. Also compare tool
`--version` output against `tools.lock`; a version mismatch (notably
apktool 2.x vs the pinned 3.x CLI) explains many "command not found /
unknown option" failures.

## Logcat/artifacts must not go public
Reference APKs, decompiled output, screenshots, `ui.xml`, and logcat
belong in a private repo only. Redact logcat (tokens, credentialed
URLs, emails, device IDs) before uploading or sharing — snippet in
`references/commands.md` — and eyeball it afterwards; the redaction
pass is a first pass, not proof.

## Agent claims done without proof
That violates this skill's core rule. Ask for the evidence pack:
badging, signature output, per-panel screenshots, ui.xml, redacted
logcat tail, and tool versions vs `tools.lock`.
