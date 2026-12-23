plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.roborazzi)
}

android {
    namespace = "fixture.ui"
    compileSdk = 36
    ndkVersion = "29.0.14206865"

    defaultConfig {
        applicationId = "fixture.ui"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"
    }

    buildFeatures {
        compose = true
    }

    testOptions {
        unitTests {
            isIncludeAndroidResources = true
        }
    }

    // -Pfailcase adds a composable without a modifier parameter (compose-lints
    // reports it in lintDebug).
    if (providers.gradleProperty("failcase").isPresent) {
        sourceSets.getByName("main").kotlin.directories.add("src/failcase/kotlin")
    }
}

dependencies {
    implementation(platform(libs.compose.bom))
    implementation(libs.compose.material3)
    lintChecks(libs.compose.lints)

    testImplementation(libs.junit)
    testImplementation(libs.robolectric)
    testImplementation(platform(libs.compose.bom))
    testImplementation(libs.compose.ui.test.junit4)
    testImplementation(libs.roborazzi)
    testImplementation(libs.roborazzi.compose)
    debugImplementation(libs.compose.ui.test.manifest)
}

// The golden colour of Greeting comes from the failcase property, so the same
// golden file passes with the default colour and fails with the other one.
tasks.withType<Test>().configureEach {
    systemProperty("fixture.failcase", providers.gradleProperty("failcase").isPresent.toString())
}
