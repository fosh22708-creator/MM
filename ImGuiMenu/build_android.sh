#!/usr/bin/env bash
# build_android.sh — Build libmenu.so (Dear ImGui mod menu) for Android ABIs.
#
# Requires: Android NDK installed, ANDROID_NDK_HOME set (or ANDROID_NDK_ROOT).
# Produces: build/<abi>/libmenu.so for each requested ABI.
#
# Usage:
#   ./build_android.sh                 # builds arm64-v8a + armeabi-v7a + x86_64
#   ./build_android.sh arm64-v8a       # build a single ABI

set -e

NDK="${ANDROID_NDK_HOME:-${ANDROID_NDK_ROOT:-}}"
if [ -z "$NDK" ]; then
    echo "ERROR: ANDROID_NDK_HOME (or ANDROID_NDK_ROOT) is not set."
    echo "Download the NDK from https://developer.android.com/ndk/downloads"
    exit 1
fi
if [ ! -f "$NDK/build/cmake/android.toolchain.cmake" ]; then
    echo "ERROR: NDK toolchain not found at $NDK/build/cmake/android.toolchain.cmake"
    exit 1
fi

# ABIs to build (override by passing an ABI as the first argument).
if [ $# -ge 1 ]; then
    ABIS="$1"
else
    ABIS="arm64-v8a armeabi-v7a x86_64"
fi

PLATFORM="${ANDROID_PLATFORM:-android-24}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

for ABI in $ABIS; do
    echo "============================================"
    echo "Building libmenu.so for $ABI ($PLATFORM)"
    echo "============================================"
    BUILD="build/$ABI"
    rm -rf "$BUILD"
    cmake -B "$BUILD" \
        -DCMAKE_TOOLCHAIN_FILE="$NDK/build/cmake/android.toolchain.cmake" \
        -DANDROID_ABI="$ABI" \
        -DANDROID_PLATFORM="$PLATFORM" \
        -DANDROID_STL=c++_shared \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_LIBRARY_OUTPUT_DIRECTORY="$(pwd)/$BUILD"
    cmake --build "$BUILD" --config Release -j
    echo "-> $BUILD/libmenu.so"
done

echo ""
echo "Done. Drop the .so into your Unity project:"
echo "  Assets/Plugins/Android/jniLibs/<abi>/libmenu.so"
