LOCAL_PATH := $(call my-dir)

include $(CLEAR_VARS)
LOCAL_MODULE := modmenu

LOCAL_SRC_FILES := \
    Main.cpp \
    Menu.cpp \
    ESP.cpp \
    imgui/imgui.cpp \
    imgui/imgui_draw.cpp \
    imgui/imgui_tables.cpp \
    imgui/imgui_widgets.cpp \
    imgui/backends/imgui_impl_opengl3.cpp

LOCAL_C_INCLUDES := $(LOCAL_PATH) $(LOCAL_PATH)/imgui

LOCAL_CPPFLAGS := -std=c++17 -O2 -fPIC -DIMGUI_IMPL_OPENGL_ES3
LOCAL_LDLIBS   := -llog -ldl -lEGL -lGLESv3
# محاذاة صفحات 16KB (مطلوبة بأندرويد 15+)
LOCAL_LDFLAGS  := -Wl,-z,max-page-size=16384

include $(BUILD_SHARED_LIBRARY)
