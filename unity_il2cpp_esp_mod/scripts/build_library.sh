#!/usr/bin/env bash
# build_library.sh - يبني المكتبة الجاهزة للدمج:
#   library/arm64-v8a/libmod.so (+ armeabi-v7a)
#   library/classes2.dex
#   library/MANIFEST.json + SHA256SUMS
# يحتاج: Android NDK + JDK + d8 (من Android SDK build-tools)
# الاستخدام: NDK=/path/ndk ANDROID_JAR=/path/android.jar D8=/path/d8 ./build_library.sh
set -e
cd "$(dirname "$0")/.."
ROOT="$PWD"
LIB="$ROOT/library"
mkdir -p "$LIB"

NDK="${NDK:-${ANDROID_NDK_HOME:-${ANDROID_NDK_ROOT:-}}}"
[ -n "$NDK" ] || { echo "[X] حدّد NDK=... (أو ANDROID_NDK_HOME)"; exit 1; }

echo "[1/3] بناء libmod.so ..."
( cd mod && ( [ -x "$NDK/ndk-build" ] && "$NDK/ndk-build" || "$NDK/build/ndk-build" ) )
for abi in arm64-v8a armeabi-v7a; do
  if [ -f "mod/libs/$abi/libmod.so" ]; then
    mkdir -p "$LIB/$abi"
    cp "mod/libs/$abi/libmod.so" "$LIB/$abi/libmod.so"
    echo "  + library/$abi/libmod.so"
  fi
done
[ -f "$LIB/arm64-v8a/libmod.so" ] || { echo "[X] فشل بناء arm64 libmod.so"; exit 1; }

echo "[2/3] بناء classes2.dex ..."
command -v javac >/dev/null || { echo "[X] javac غير موجود (ثبّت JDK) — أو ابنِ dex بـ Android Studio (شوف README)"; exit 1; }
D8="${D8:-d8}"
command -v "$D8" >/dev/null || { echo "[X] d8 غير موجود — حدّده بـ D8=/مسار/d8 من build-tools"; exit 1; }
[ -n "$ANDROID_JAR" ] || { echo "[X] حدّد ANDROID_JAR=.../platforms/android-3x/android.jar"; exit 1; }

rm -rf /tmp/modmenu_classes && mkdir -p /tmp/modmenu_classes
javac -source 8 -target 8 -cp "$ANDROID_JAR" -d /tmp/modmenu_classes \
  $(find mod/java -name "*.java")
rm -rf /tmp/modmenu_dex && mkdir -p /tmp/modmenu_dex
"$D8" --output /tmp/modmenu_dex /tmp/modmenu_classes/com/modmenu/*.class
cp /tmp/modmenu_dex/classes.dex "$LIB/classes2.dex"
echo "  + library/classes2.dex"

echo "[3/3] MANIFEST + SHA256 ..."
( cd "$LIB" && find . -type f \( -name "*.so" -o -name "*.dex" \) | sort | xargs sha256sum > SHA256SUMS )
cat > "$LIB/MANIFEST.json" <<EOF
{
  "name": "UnityEspMod (MobESP Lib)",
  "version": "1.0.0",
  "entry": "com.modmenu.ModInitProvider (ContentProvider) أو ModLoader.init(Activity)",
  "dex": "classes2.dex -> جذر الـ APK",
  "native": "libmod.so -> lib/<abi>/ (انسخ الـ ABI الموجود باللعبة فقط)",
  "manifest_patch": "provider واحد داخل <application> (scripts/patch_manifest.py)",
  "game_target": "Unity IL2CPP + Morpeh ECS (PedViewProvider ESP)",
  "files": $(cd "$LIB" && find . -type f \( -name "*.so" -o -name "*.dex" \) | sort | python3 -c "import sys,json; print(json.dumps([l.strip() for l in sys.stdin]))")
}
EOF
echo "--- library محتوياتها ---"
find "$LIB" -type f | sort
ls -lh "$LIB"/*.so "$LIB"/*/*.so "$LIB"/*.dex 2>/dev/null || true
echo "[جاهز] الآن ادمجها: scripts/merge_into_game.sh <game.apk>"
