plugins {
    alias(libs.plugins.kotlin.jvm)
}

kotlin {
    explicitApi()
    jvmToolchain(17)
}

// -Pfailcase adds one public function that api/sdk.api does not list.
if (providers.gradleProperty("failcase").isPresent) {
    sourceSets.main {
        kotlin.srcDir("src/failcase/kotlin")
    }
}
