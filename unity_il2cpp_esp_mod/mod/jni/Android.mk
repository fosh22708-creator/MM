LOCAL_PATH := $(call my-dir)

include $(CLEAR_VARS)
LOCAL_MODULE := mod
LOCAL_SRC_FILES := Main.cpp Il2cppResolver.cpp UnityEsp.cpp
LOCAL_LDLIBS := -llog -ldl
LOCAL_CFLAGS := -O2 -fvisibility=hidden -Wall
LOCAL_CXXFLAGS := -O2 -fvisibility=hidden -Wall -std=c++17 -fno-rtti -fno-exceptions
include $(BUILD_SHARED_LIBRARY)
