#include <jni.h>

#include "core.hpp"

extern "C" {

JNIEXPORT jint JNICALL Java_fixture_jni_Native_sum(JNIEnv* env, jclass, jintArray array) {
    const jsize length = env->GetArrayLength(array);
    jint* values = env->GetIntArrayElements(array, nullptr);
    const int total = fixture::sum(values, static_cast<std::size_t>(length));
    env->ReleaseIntArrayElements(array, values, JNI_ABORT);
    return total;
}

// Looks up a class that does not exist. FindClass leaves a pending exception.
// With check set the code tests for it and clears it. Without, it makes another
// JNI call while the exception is pending, which -Xcheck:jni reports as
// "WARNING in native method".
JNIEXPORT jint JNICALL Java_fixture_jni_Native_missingClass(JNIEnv* env, jclass, jboolean check) {
    jclass missing = env->FindClass("fixture/jni/Missing");
    if (check == JNI_TRUE && env->ExceptionCheck() == JNI_TRUE) {
        env->ExceptionClear();
        return 0;
    }
    jstring text = env->NewStringUTF("x");
    env->DeleteLocalRef(text);
    env->ExceptionClear();
    return missing == nullptr ? 0 : 1;
}

}  // extern "C"
