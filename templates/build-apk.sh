#!/usr/bin/env bash
# Manual APK+AAB build template (no Gradle). Read before running.
# Usage:
#   source ./config.env
#   APP_DIR=/path/to/app APP_NAME=MyApp PKG_PATH=com/example/myapp \
#   VERSION_CODE=1 VERSION_NAME=1.0 bash templates/build-apk.sh
# Expected layout:
#   $APP_DIR/app/src/main/java/<pkg path>/*.kt
#   $APP_DIR/app/src/main/AndroidManifest.xml   (with package="..." attribute)
#   $APP_DIR/app/src/main/assets/               (optional)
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
TARGET_SDK="${TARGET_SDK:-35}"
KEYSTORE="${KEYSTORE:?set KEYSTORE to your own keystore}"
KEY_ALIAS="${KEY_ALIAS:-androiddebugkey}"
# Passwords come from the environment, never hard-code real ones here.
KEYSTORE_PASS="${KEYSTORE_PASS:-android}"
KEY_PASS="${KEY_PASS:-android}"

export PATH="$JAVA_HOME/bin:$PATH"
B="$APP_DIR/build"
mkdir -p "$B/classes" "$B/dex"

echo "== compile =="
"$KOTLINC_HOME/bin/kotlinc" "$APP_DIR"/app/src/main/java/"$PKG_PATH"/*.kt \
  -cp "$AJ" -d "$B/classes.jar"

echo "== dex =="
"$BT/d8" --lib "$AJ" --min-api "$MIN_SDK" --output "$B/dex" \
  "$B/classes.jar" "$KOTLINC_HOME/lib/kotlin-stdlib.jar"

echo "== link APK =="
AAPT2_ARGS=(-o "$B/base-unsigned.apk" -I "$AJ"
  --manifest "$APP_DIR/app/src/main/AndroidManifest.xml"
  --min-sdk-version "$MIN_SDK" --target-sdk-version "$TARGET_SDK"
  --version-code "$VERSION_CODE" --version-name "$VERSION_NAME")
[ -d "$APP_DIR/app/src/main/assets" ] && AAPT2_ARGS+=(-A "$APP_DIR/app/src/main/assets")
"$BT/aapt2" link "${AAPT2_ARGS[@]}"
(cd "$B/dex" && zip -q "$B/base-unsigned.apk" classes.dex)

echo "== align + sign =="
"$BT/zipalign" -f 4 "$B/base-unsigned.apk" "$B/aligned.apk"
"$BT/apksigner" sign --ks "$KEYSTORE" --ks-key-alias "$KEY_ALIAS" \
  --ks-pass "pass:$KEYSTORE_PASS" --key-pass "pass:$KEY_PASS" \
  --out "$B/$APP_NAME.apk" "$B/aligned.apk"
"$BT/apksigner" verify "$B/$APP_NAME.apk" && echo SIGN_OK
"$BT/aapt" dump badging "$B/$APP_NAME.apk" | head -3

if [ -n "${BUNDLETOOL:-}" ]; then
  echo "== AAB =="
  mkdir -p "$B/base/manifest" "$B/base/dex"
  "$BT/aapt2" link --proto-format -o "$B/proto.apk" -I "$AJ" \
    --manifest "$APP_DIR/app/src/main/AndroidManifest.xml" \
    --min-sdk-version "$MIN_SDK" --target-sdk-version "$TARGET_SDK" \
    --version-code "$VERSION_CODE" --version-name "$VERSION_NAME"
  (cd "$B" && unzip -oq proto.apk AndroidManifest.xml resources.pb)
  mv "$B/AndroidManifest.xml" "$B/base/manifest/AndroidManifest.xml"
  mv "$B/resources.pb" "$B/base/resources.pb"
  cp "$B/dex/classes.dex" "$B/base/dex/classes.dex"
  (cd "$B" && zip -qr base.zip base)
  java -jar "$BUNDLETOOL" build-bundle --modules="$B/base.zip" \
    --output="$B/$APP_NAME.aab"
  java -jar "$BUNDLETOOL" validate --bundle="$B/$APP_NAME.aab"
  echo AAB_OK
fi

echo "DONE: $B/$APP_NAME.apk"
