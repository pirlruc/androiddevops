plugins {
    alias(libs.plugins.kotlin.jvm)
}

kotlin {
    jvmToolchain(17)
}

dependencies {
    testImplementation(libs.junit)
}

val nativeBuild = layout.buildDirectory.dir("native")

val buildNative by tasks.registering(Exec::class) {
    val source = rootProject.layout.projectDirectory.dir("native")
    inputs.dir(source)
    outputs.dir(nativeBuild)
    commandLine("bash", "-c", "cmake -S '$source' -B '${nativeBuild.get()}' -DCMAKE_BUILD_TYPE=Release && cmake --build '${nativeBuild.get()}' --target fixturejni")
}

tasks.test {
    dependsOn(buildNative)
    systemProperty("fixture.jni.lib", nativeBuild.get().file("libfixturejni.so").asFile.path)
    // -Pfailcase skips the exception check in the native code, which -Xcheck:jni reports.
    systemProperty("fixture.failcase", providers.gradleProperty("failcase").isPresent.toString())
    testLogging.showStandardStreams = true
}
