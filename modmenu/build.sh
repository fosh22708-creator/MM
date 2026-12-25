#!/usr/bin/env bash
# يبني libmodmenu.so باستخدام ndk-build من Android NDK
set -e
cd "$(dirname "$0")"

NDKBUILD=""
if [ -n "$ANDROID_NDK_HOME" ] && [ -x "$ANDROID_NDK_HOME/ndk-build" ]; then
  NDKBUILD="$ANDROID_NDK_HOME/ndk-build"
elif [ -x "$HOME/Android/Sdk/ndk-build" ]; then
  NDKBUILD="$HOME/Android/Sdk/ndk-build"
else
  for d in "$HOME/Android/Sdk/ndk/"*/ndk-build "$HOME/android-sdk/ndk/"*/ndk-build; do
    if [ -x "$d" ]; then NDKBUILD="$d"; break; fi
  done
fi

if [ -z "$NDKBUILD" ]; then
  echo "ما لكيت ndk-build! ثبّت Android NDK أول (Android Studio > SDK Manager > NDK)،"
  echo "أو حدّد مساره بنفسك:"
  echo "  ANDROID_NDK_HOME=/path/to/ndk bash build.sh"
  exit 1
fi

echo "Using ndk-build: $NDKBUILD"
JOBS="${JOBS:-4}"
"$NDKBUILD" -C jni -j"$JOBS"

# ndk-build قد يضع libs تحت jni/ أو جذر المشروع حسب إصدار NDK
# وطريقة Invocation، لذلك ندوّر على الناتج بدل افتراض مسار واحد.
SO=$(find . -type f -path '*/libs/arm64-v8a/libmodmenu.so' -print -quit)
if [ -z "$SO" ]; then
  echo "البناء كمّل لكن libmodmenu.so ما انوجد تحت libs/arm64-v8a" >&2
  find . -type f -name 'libmodmenu.so' -print >&2
  exit 1
fi
mkdir -p out
cp -f "$SO" out/libmodmenu.so
echo ""
echo "✔ انبنى بنجاح: modmenu/out/libmodmenu.so"
echo "التالي: python3 inject.py --decoded <مجلد apktool> --so out/libmodmenu.so"
