plugins {
    id("com.android.application") version "8.13.2"
    id("org.jetbrains.kotlin.android") version "2.2.21"
}
android {
    namespace = "jp.kinoko.hybrid"
    compileSdk = 36
    defaultConfig {
        applicationId = "jp.kinoko.hybrid.lab02"
        minSdk = 30
        targetSdk = 36
        versionCode = 6
        versionName = "0.2.2-lab2"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}
kotlin { jvmToolchain(17) }
