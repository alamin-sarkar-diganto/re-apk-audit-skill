#!/usr/bin/env bash
# Manual APK+AAB build template (no Gradle). Read before running.
# Runs in the agent's Linux environment (bash 4+); the user/dev OS is irrelevant.
# Usage:
#   source ./config.env
#   APP_DIR=/path/to/app APP_NAME=MyApp PKG_PATH=com/example/myapp \
#   VERSION_CODE=1 VERSION_NAME=1.0 bash templates/build-apk.sh
# Expected layout:
#   $APP_DIR/app/src/main/java/<pkg path>/**/*.kt  (subpackages included)
#   $APP_DIR/app/src/main/AndroidManifest.xml   (with package="..." attribute)
#   $APP_DIR/app/src/main/res/                  (optional; compiled+linked)
#   $APP_DIR/app/src/main/assets/               (optional; APK + AAB)
# Limits: no native .so packaging, no library AARs / resource merging
# from dependencies, no data-binding/codegen. Apps needing those should
# use the Gradle route instead of this template.
set -euo pipefail

: "${JAVA_HOME:?set JAVA_HOME (JDK 17) in config.env}"
: "${SDK:?set SDK in config.env}"
: "${BT:?set BT (build-tools dir) in config.env}"
: "${AJ:?set AJ (android.jar) in config.env}"
: "${KOTLINC_HOME:?set KOTLINC_HOME in config.env}"
: "${APP_DIR:?set APP_DIR}"
: "${APP_NAME:?set APP_NAME}"
: "${PKG_PATH:?set PKG_PATH e.g. com/example/myapp}"
VERSION_CODE="${VERSION_CODE:-1}"
VERSION_NAME="${VERSION_NAME:-1.0}"
MIN_SDK="${MIN_SDK:-24}"
TARGET_SDK="${TARGET_SDK:-36}"
KEYSTORE="${KEYSTORE:?set KEYSTORE to your own keystore}"
KEY_ALIAS="${KEY_ALIAS:-androiddebugkey}"
# Passwords come from the environment, never hard-code real ones here.
KEYSTORE_PASS="${KEYSTORE_PASS:-android}"
KEY_PASS="${KEY_PASS:-android}"
# F-12: never silently ship debug-signed builds; passwords via env: only.
if [ "$KEYSTORE_PASS" = "android" ] && [ "${ALLOW_DEBUG_SIGNING:-}" != "1" ]; then
  echo "error: default debug keystore password in use. Set KEYSTORE_PASS/KEY_PASS" >&2
  echo "       for a real keystore, or ALLOW_DEBUG_SIGNING=1 for a debug build." >&2
  exit 1
fi
export KEYSTORE_PASS KEY_PASS

export PATH="$JAVA_HOME/bin:$PATH"
B="$APP_DIR/build"
# F-06: clean build dir every run (guarded: only $APP_DIR/build).
case "$B" in */build) rm -rf "$B" ;; *) echo "refusing to clean $B" >&2; exit 1 ;; esac
mkdir -p "$B/classes" "$B/dex"

echo "== compile =="
# All Kotlin sources under the package dir, subpackages included.
mapfile -t KT_SOURCES < <(find "$APP_DIR/app/src/main/java/$PKG_PATH" -name '*.kt' | sort)
[ "${#KT_SOURCES[@]}" -gt 0 ] || { echo "no .kt sources found" >&2; exit 1; }
"$KOTLINC_HOME/bin/kotlinc" "${KT_SOURCES[@]}" -cp "$AJ" -d "$B/classes.jar"

# Compile res/ (if present) so @string/@layout refs link on any machine.
RES_FLAT=()
if [ -d "$APP_DIR/app/src/main/res" ]; then
  mkdir -p "$B/res-flat"
  "$BT/aapt2" compile --dir "$APP_DIR/app/src/main/res" -o "$B/res-flat"
  for f in "$B"/res-flat/*.flat; do RES_FLAT+=(-R "$f"); done
fi

echo "== dex =="
"$BT/d8" --lib "$AJ" --min-api "$MIN_SDK" --output "$B/dex" \
  "$B/classes.jar" "$KOTLINC_HOME/lib/kotlin-stdlib.jar"

echo "== link APK =="
AAPT2_ARGS=(-o "$B/base-unsigned.apk" -I "$AJ"
  --manifest "$APP_DIR/app/src/main/AndroidManifest.xml"
  --min-sdk-version "$MIN_SDK" --target-sdk-version "$TARGET_SDK"
  --version-code "$VERSION_CODE" --version-name "$VERSION_NAME")
[ -d "$APP_DIR/app/src/main/assets" ] && AAPT2_ARGS+=(-A "$APP_DIR/app/src/main/assets")
"$BT/aapt2" link "${AAPT2_ARGS[@]}" "${RES_FLAT[@]}"
# All dex files (multidex: classes.dex, classes2.dex, ...).
(cd "$B/dex" && zip -q "$B/base-unsigned.apk" classes*.dex)

echo "== align + sign =="
"$BT/zipalign" -f 4 "$B/base-unsigned.apk" "$B/aligned.apk"
"$BT/zipalign" -c 4 "$B/aligned.apk" && echo ALIGN_OK
"$BT/apksigner" sign --ks "$KEYSTORE" --ks-key-alias "$KEY_ALIAS" \
  --ks-pass env:KEYSTORE_PASS --key-pass env:KEY_PASS \
  --out "$B/$APP_NAME.apk" "$B/aligned.apk"
"$BT/apksigner" verify --verbose "$B/$APP_NAME.apk" && echo SIGN_OK
"$BT/aapt" dump badging "$B/$APP_NAME.apk" | head -3

if [ -n "${BUNDLETOOL:-}" ]; then
  echo "== AAB =="
  mkdir -p "$B/base/manifest" "$B/base/dex"
  "$BT/aapt2" link --proto-format -o "$B/proto.apk" -I "$AJ" \
    --manifest "$APP_DIR/app/src/main/AndroidManifest.xml" \
    --min-sdk-version "$MIN_SDK" --target-sdk-version "$TARGET_SDK" \
    --version-code "$VERSION_CODE" --version-name "$VERSION_NAME" \
    "${RES_FLAT[@]}"
  (cd "$B" && unzip -oq proto.apk AndroidManifest.xml resources.pb 'res/*' || true)
  mv "$B/AndroidManifest.xml" "$B/base/manifest/AndroidManifest.xml"
  # Code-only apps may have no resources.pb (F-06): only move if present.
  [ -f "$B/resources.pb" ] && mv "$B/resources.pb" "$B/base/resources.pb"
  [ -d "$B/res" ] && mv "$B/res" "$B/base/res"
  cp "$B"/dex/classes*.dex "$B/base/dex/"
  # Assets must go in the base module too, or the AAB install loses them.
  if [ -d "$APP_DIR/app/src/main/assets" ]; then
    mkdir -p "$B/base/assets"
    cp -r "$APP_DIR/app/src/main/assets/." "$B/base/assets/"
  fi
  (cd "$B" && zip -qr base.zip base)
  java -jar "$BUNDLETOOL" build-bundle --modules="$B/base.zip" \
    --output="$B/$APP_NAME.aab"
  java -jar "$BUNDLETOOL" validate --bundle="$B/$APP_NAME.aab"
  echo AAB_OK
fi

echo "DONE: $B/$APP_NAME.apk"
