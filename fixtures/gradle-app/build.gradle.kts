// A minimal Gradle project for the caller harness. It has no Android plugin, so
// it needs only a JDK. The same project gives both cases: `test` passes, and
// `test -Pfailcase` runs the one test that fails.
plugins {
    java
}

repositories {
    mavenCentral()
}

dependencies {
    testImplementation(platform("org.junit:junit-bom:5.11.4"))
    testImplementation("org.junit.jupiter:junit-jupiter")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")
}

tasks.test {
    useJUnitPlatform {
        if (project.hasProperty("failcase")) includeTags("failcase") else excludeTags("failcase")
    }
}
