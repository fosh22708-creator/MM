#!/usr/bin/env bash
# بناء libmod.so بـ Android NDK
# الاستخدام:  NDK=/path/to/android-ndk-r26 ./build_lib.sh
set -e
cd "$(dirname "$0")/../mod"

NDK="${NDK:-${ANDROID_NDK_HOME:-${ANDROID_NDK_ROOT:-}}}"
if [ -z "$NDK" ]; then
  echo "[X] حدّد مسار NDK:  NDK=/path/to/ndk ./build_lib.sh"
  echo "    نزّل NDK من Android Studio (SDK Manager > NDK) أو:"
  echo "    https://developer.android.com/ndk/downloads"
  exit 1
fi

# ndk-build موجود بـ NDK مباشرة (نسخ r26-) أو بـ build/ (نسخ أحدث)
if [ -x "$NDK/ndk-build" ]; then
  "$NDK/ndk-build" -j"$(nproc 2>/dev/null || echo 4)"
elif [ -x "$NDK/build/ndk-build" ]; then
  "$NDK/build/ndk-build" -j"$(nproc 2>/dev/null || echo 4)"
else
  echo "[X] ndk-build ما لكيتُه في: $NDK"; exit 1
fi

echo "--- الناتج ---"
find libs -name "libmod.so" -exec ls -lh {} \;
echo "انسخ libmod.so إلى مجلد lib/<abi>/ داخل الـ APK المفكوك (شوف README_AR.md)"
