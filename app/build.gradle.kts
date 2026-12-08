plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.serialization")
}

android {
    namespace = "lamginx.reartama"
    compileSdk = 36

    buildFeatures { aidl = true; buildConfig = true }

    defaultConfig {
        applicationId = "lamginx.reartama"
        minSdk = 34
        targetSdk = 36
        versionCode = (System.getenv("VERSION_CODE") ?: "1").toInt()
        versionName = System.getenv("CI_COMMIT_TAG")?.removePrefix("v") ?: "0.1.0-dev"
        ndk { abiFilters += "arm64-v8a" }
        manifestPlaceholders["appLabel"] = "Rear Tamagotchi"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    // Release signing comes from the environment, never from a file in the repository.
    // Without credentials the release is left unsigned, so it refuses to install rather
    // than installing under the public debug key.
    val releaseStore = System.getenv("KEYSTORE_PATH")
    if (releaseStore != null) {
        signingConfigs.create("release") {
            storeFile = file(releaseStore)
            storePassword = System.getenv("KEYSTORE_PASSWORD")
            keyAlias = System.getenv("KEY_ALIAS")
            keyPassword = System.getenv("KEY_PASSWORD")
        }
    }

    buildTypes {
        debug {
            applicationIdSuffix = ".dev"
            manifestPlaceholders["appLabel"] = "Rear Tamagotchi (dev)"
        }
        release {
            isMinifyEnabled = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            isDebuggable = false
            signingConfig = signingConfigs.findByName("release")
        }
    }

    testOptions { unitTests { isIncludeAndroidResources = true } }
}

kotlin { compilerOptions { jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17) } }

dependencies {
    implementation("org.lsposed.hiddenapibypass:hiddenapibypass:6.1")
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.activity:activity-ktx:1.9.3")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.7")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0")
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.7.3")
    implementation("com.squareup.okhttp3:okhttp:4.12.0")
    implementation("dev.rikka.shizuku:api:13.1.5")
    implementation("dev.rikka.shizuku:provider:13.1.5")
    implementation("androidx.webkit:webkit:1.12.1")

    testImplementation("junit:junit:4.13.2")
    testImplementation("com.squareup.okhttp3:mockwebserver:4.12.0")
    testImplementation("org.robolectric:robolectric:4.13")
    testImplementation("androidx.test:core:1.5.0")
}

val tamawebOut = layout.buildDirectory.dir("generated/tamaweb/assets")

val syncTamaweb by tasks.registering(Sync::class) {
    from(rootProject.file("Tamaweb")) {
        exclude(
            "blog/**", "creator/**", "growth-chart/**", "scripts/**", ".github/**", ".vscode/**",
            ".git*", "*.pdn", "service-worker.js", "manifest.webmanifest", "googlef*.html",
            "android-icon-*", "apple-icon*", "ms-icon-*", "favicon*", "maskable_icon_*",
            "splash-*", "browserconfig.xml",
        )
        into("tamaweb")
    }
    from(rootProject.file("web/phone")) { into("phone") }
    into(tamawebOut)
    doLast {
        val index = tamawebOut.get().file("tamaweb/index.html").asFile
        index.writeText(TamawebIndexPatch.patch(index.readText()))
    }
}

android.sourceSets.getByName("main").assets.srcDir(syncTamaweb.map { tamawebOut })
tasks.named("preBuild") { dependsOn(syncTamaweb) }
