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

## Agent claims done without proof
That violates this skill's core rule. Ask for the evidence pack:
badging, signature output, per-panel screenshots, ui.xml, logcat tail.
