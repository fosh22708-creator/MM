# CMakeLists.txt — Builds libmenu.so (Dear ImGui mod menu) for Android.
#
# Build with the Android NDK toolchain, e.g.:
#   cmake -B build -DCMAKE_TOOLCHAIN_FILE=$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake \
#         -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-24
#   cmake --build build
#
# Produces: build/libmenu.so  (drop into your Unity project's jniLibs/<abi>/)

cmake_minimum_required(VERSION 3.18)
project(MenuMod LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# ---- Sources ----
set(IMGUI_DIR ${CMAKE_CURRENT_SOURCE_DIR}/imgui)
set(IMGUI_SOURCES
    ${IMGUI_DIR}/imgui.cpp
    ${IMGUI_DIR}/imgui_draw.cpp
    ${IMGUI_DIR}/imgui_tables.cpp
    ${IMGUI_DIR}/imgui_widgets.cpp
    ${IMGUI_DIR}/backends/imgui_impl_opengl3.cpp
)

set(MENU_SOURCES
    ${CMAKE_CURRENT_SOURCE_DIR}/src/menu.cpp
)

set(INJECT_SOURCES
    ${CMAKE_CURRENT_SOURCE_DIR}/src/inject.cpp
)

# ---- Variant 1: libmenu.so (Unity-source driven) ----
# The menu is driven by C# through the menu_* C API. No hooks installed.
add_library(menu SHARED ${IMGUI_SOURCES} ${MENU_SOURCES})

target_include_directories(menu PRIVATE
    ${IMGUI_DIR}
    ${IMGUI_DIR}/backends
    ${CMAKE_CURRENT_SOURCE_DIR}/src
)

# Force OpenGL ES 3 on Android (auto-detected by the backend, but be explicit).
target_compile_definitions(menu PRIVATE IMGUI_IMPL_OPENGL_ES3)

# Android: link the GLESv3 / EGL libraries the backend loads from.
if(ANDROID)
    target_link_libraries(menu PRIVATE
        GLESv3
        EGL
        android
        log
    )
endif()

# Keep symbols for the extern "C" API so Unity's P/Invoke can find them.
set_target_properties(menu PROPERTIES
    CXX_VISIBILITY_PRESET default
    VISIBILITY_INLINES_HIDDEN OFF
)

# ---- Variant 2: libmenu_inject.so (APK drop-in) ----
# Self-hooks the game's GL + input pipeline on load (MENU_AUTO_HOOK). Works on
# a packaged IL2CPP APK with no source and no Unity runtime control. Includes
# inject.cpp (hook engine + ESP memory reader).
add_library(menu_inject SHARED ${IMGUI_SOURCES} ${MENU_SOURCES} ${INJECT_SOURCES})

target_include_directories(menu_inject PRIVATE
    ${IMGUI_DIR}
    ${IMGUI_DIR}/backends
    ${CMAKE_CURRENT_SOURCE_DIR}/src
)

target_compile_definitions(menu_inject PRIVATE IMGUI_IMPL_OPENGL_ES3 MENU_AUTO_HOOK)

if(ANDROID)
    target_link_libraries(menu_inject PRIVATE
        GLESv3
        EGL
        android
        log
        dl
    )
endif()

set_target_properties(menu_inject PROPERTIES
    CXX_VISIBILITY_PRESET default
    VISIBILITY_INLINES_HIDDEN OFF
)
