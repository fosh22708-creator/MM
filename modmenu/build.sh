#!/usr/bin/env bash
# يبني libmodmenu.so — أولاً بـ Android NDK (ndk-build)، وإذا ما توفّر
# يرجع للبناء بـ zig (musl) بدون NDK. كلاهما ينتج نفس الناتج:
#   modmenu/out/libmodmenu.so  (ARM64 shared library)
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

build_with_ndk() {
  echo "Using ndk-build: $NDKBUILD"
  JOBS="${JOBS:-4}"
  "$NDKBUILD" -C jni -j"$JOBS"

  # ndk-build قد يضع libs تحت jni/ أو جذر المشروع حسب إصدار NDK
  # وطريقة Invocation، لذلك ندوّر على الناتج بدل افتراض مسار واحد.
  SO=$(find . -type f -path '*/libs/arm64-v8a/libmodmenu.so' -print -quit)
  if [ -z "$SO" ]; then
    echo "البناء كمّل لكن libmodmenu.so ما انوجد تحت libs/arm64-v8a" >&2
    find . -type f -name 'libmodmenu.so' -print >&2
    return 1
  fi
  mkdir -p out
  cp -f "$SO" out/libmodmenu.so
}

build_with_zig() {
  # zig c++ يبني مباشرة بدون NDK. يحتاج هيدرات sysroot_include/
  # (jni.h وandroid/log.h وGLES3/EGL/KHR) — موجودة بالمشروع.
  # ملاحظة: zig يربط ضد musl بدل bionic؛ الرموز الخارجية (JNI/EGL/GL/log)
  # تُحل وقت التشغيل داخل عملية اللعبة، وهذا مقبول للـ DT_NEEDED hook.
  ZIG=()
  if command -v zig >/dev/null 2>&1; then
    ZIG=(zig)
  elif [ -x "$HOME/.venv/bin/zig" ]; then
    ZIG=("$HOME/.venv/bin/zig")
  elif [ -x ".venv/bin/zig" ]; then
    ZIG=(".venv/bin/zig")
  elif [ -x "../.venv/bin/zig" ]; then
    ZIG=("../.venv/bin/zig")
  elif python3 -c "import ziglang" >/dev/null 2>&1; then
    ZIG=(python3 -m ziglang)
  elif [ -x "../.venv/bin/python" ] && ../.venv/bin/python -c "import ziglang" >/dev/null 2>&1; then
    ZIG=(../.venv/bin/python -m ziglang)
  fi
  if [ "${#ZIG[@]}" -eq 0 ]; then
    echo "ما لكيت zig أيضاً. ثبّته بـ: pip install ziglang" >&2
    return 1
  fi
  echo "Using zig: ${ZIG[*]} ($("${ZIG[@]}" version))"
  mkdir -p out
  "${ZIG[@]}" c++ -target aarch64-linux-musl -shared -fPIC -std=c++17 -O2 \
    -DIMGUI_IMPL_OPENGL_ES3 \
    -isystem sysroot_include -I jni -I jni/imgui \
    jni/Main.cpp jni/Menu.cpp jni/ESP.cpp \
    jni/imgui/imgui.cpp jni/imgui/imgui_draw.cpp \
    jni/imgui/imgui_tables.cpp jni/imgui/imgui_widgets.cpp \
    jni/imgui/backends/imgui_impl_opengl3.cpp \
    -o out/libmodmenu.so
}

if [ -n "$NDKBUILD" ]; then
  build_with_ndk
else
  echo "ما لكيت ndk-build — أجرّب البناء بـ zig..."
  build_with_zig
fi

echo ""
echo "✔ انبنى بنجاح: modmenu/out/libmodmenu.so"
echo "التالي: python3 inject.py --decoded <مجلد apktool> --so out/libmodmenu.so"
