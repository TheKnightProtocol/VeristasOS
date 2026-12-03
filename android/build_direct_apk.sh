#!/bin/bash
set -e

SDK_DIR="/Users/hexahealth/Library/Android/sdk"
BUILD_TOOLS="$SDK_DIR/build-tools/34.0.0"
PLATFORM_JAR="$SDK_DIR/platforms/android-34/android.jar"
APP_DIR="/Users/hexahealth/Desktop/VeristasOS/android/app"
OUT_DIR="/Users/hexahealth/Desktop/VeristasOS/android/build_out"

rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR/compiled_res"
mkdir -p "$OUT_DIR/classes"
mkdir -p "$OUT_DIR/gen"

echo "=== 0. Syncing latest frontend web app assets ==="
mkdir -p "$APP_DIR/src/main/assets"
cp -f "/Users/hexahealth/Desktop/VeristasOS/frontend/index.html" "$APP_DIR/src/main/assets/"
cp -f "/Users/hexahealth/Desktop/VeristasOS/frontend/app.js" "$APP_DIR/src/main/assets/"
cp -f "/Users/hexahealth/Desktop/VeristasOS/frontend/i18n.js" "$APP_DIR/src/main/assets/"
cp -f "/Users/hexahealth/Desktop/VeristasOS/frontend/style.css" "$APP_DIR/src/main/assets/"
cp -f "/Users/hexahealth/Desktop/VeristasOS/frontend/manifest.json" "$APP_DIR/src/main/assets/"

echo "=== 1. Compiling resources with aapt2 ==="
"$BUILD_TOOLS/aapt2" compile --dir "$APP_DIR/src/main/res" -o "$OUT_DIR/compiled_res.zip"

echo "=== 2. Linking resources with aapt2 ==="
"$BUILD_TOOLS/aapt2" link \
    -I "$PLATFORM_JAR" \
    --manifest "$APP_DIR/src/main/AndroidManifest.xml" \
    --min-sdk-version 24 \
    --target-sdk-version 34 \
    --version-code 1 \
    --version-name "1.0.0" \
    --compile-sdk-version-code 34 \
    --compile-sdk-version-name "14" \
    -A "$APP_DIR/src/main/assets" \
    --java "$OUT_DIR/gen" \
    -o "$OUT_DIR/unaligned.apk" \
    "$OUT_DIR/compiled_res.zip"

echo "=== 3. Compiling Java sources with javac ==="
javac -source 8 -target 8 \
    -bootclasspath "$PLATFORM_JAR" \
    -cp "$PLATFORM_JAR:$OUT_DIR/gen" \
    -d "$OUT_DIR/classes" \
    $(find "$APP_DIR/src/main/java" -name "*.java") \
    $(find "$OUT_DIR/gen" -name "*.java")

echo "=== 4. Dexing classes with d8 ==="
"$BUILD_TOOLS/d8" \
    --min-api 24 \
    --output "$OUT_DIR" \
    --lib "$PLATFORM_JAR" \
    $(find "$OUT_DIR/classes" -name "*.class")

echo "=== 5. Adding classes.dex to APK ==="
cd "$OUT_DIR"
jar -uf unaligned.apk classes.dex

echo "=== 6. Zipaligning APK ==="
"$BUILD_TOOLS/zipalign" -f -v 4 unaligned.apk aligned.apk

echo "=== 7. Signing APK with debug keystore ==="
DEBUG_KEYSTORE="$OUT_DIR/debug.keystore"
if [ ! -f "$DEBUG_KEYSTORE" ]; then
    keytool -genkey -v -keystore "$DEBUG_KEYSTORE" -storepass android -alias androiddebugkey -keypass android -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Android Debug,O=Android,C=US"
fi

"$BUILD_TOOLS/apksigner" sign \
    --ks "$DEBUG_KEYSTORE" \
    --ks-pass pass:android \
    --out "$OUT_DIR/VeristasOS_Mobile_Guard.apk" \
    "$OUT_DIR/aligned.apk"

mkdir -p "/Users/hexahealth/Desktop/VeristasOS/frontend/download"
cp "$OUT_DIR/VeristasOS_Mobile_Guard.apk" "/Users/hexahealth/Desktop/VeristasOS/frontend/download/VeristasOS_Mobile_Guard.apk"

echo "=== BUILD COMPLETE! APK created at: $OUT_DIR/VeristasOS_Mobile_Guard.apk ==="
ls -lh "$OUT_DIR/VeristasOS_Mobile_Guard.apk"
