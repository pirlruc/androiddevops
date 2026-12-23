// A fixture for the quality modes of android-gradle-ci.yml and for
// android-jni-checks.yml. Each mode has a pass and a fail variant, picked by
// the Gradle property -Pfailcase (the same switch as fixtures/gradle-app):
//   verifyRoborazziDebug  the golden colour differs
//   lintDebug             a composable has no modifier parameter
//   apiCheck              :sdk has a public function that api/sdk.api lacks
//   :jni:test             the native code skips an exception check
plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.kotlin.jvm) apply false
    alias(libs.plugins.kotlin.compose) apply false
    alias(libs.plugins.roborazzi) apply false
    alias(libs.plugins.bcv)
}

// Only :sdk is a published library (KT-API-006). Its dump is sdk/api/sdk.api.
apiValidation {
    ignoredProjects.addAll(listOf("app", "jni"))
}
