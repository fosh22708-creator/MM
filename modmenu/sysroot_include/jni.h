#pragma once
// Minimal jni.h — يكفي لبناء libmodmenu.so بدون JDK/NDK.
// الأنواع مطابقة لواجهة JNI القياسية (ABI ثابتة عبر Compilers).
#include <stdint.h>
#include <stdarg.h>

#ifdef __cplusplus
extern "C" {
#endif

#define JNIEXPORT __attribute__((visibility("default")))
#define JNICALL
#define JNIIMPORT __attribute__((visibility("default")))

typedef int8_t   jboolean;
typedef int8_t   jbyte;
typedef uint16_t jchar;
typedef int16_t  jshort;
typedef int32_t  jint;
typedef int64_t  jlong;
typedef float    jfloat;
typedef double   jdouble;
typedef jint     jsize;

typedef void* jobject;
typedef jobject jclass;
typedef jobject jstring;
typedef jobject jarray;
typedef jobject jthrowable;
typedef jobject jweak;

typedef union jvalue {
    jboolean z; jbyte b; jchar c; jshort s; jint i; jlong j;
    jfloat f; jdouble d; jobject l;
} jvalue;

typedef struct _jobject* jobjectRef;

struct _JNIEnv;
struct _JavaVM;

typedef const struct JNINativeInterface* JNIEnv;
typedef const struct JNIInvokeInterface* JavaVM;

#define JNI_VERSION_1_6 0x00010006
#define JNI_OK        0
#define JNI_ERR       (-1)
#define JNI_EDETACHED (-2)
#define JNI_EVERSION  (-3)

typedef jint (JNICALL *JNI_OnLoad_t)(JavaVM* vm, void* reserved);
typedef void (JNICALL *JNI_OnUnload_t)(JavaVM* vm, void* reserved);

#ifdef __cplusplus
}
#endif
