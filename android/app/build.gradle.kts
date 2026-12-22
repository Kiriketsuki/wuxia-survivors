import java.util.Properties

plugins {
    id("com.android.application")
}

// tools/android/build.mjs creates the key and this file. Without them the APK stays unsigned.
val signingFile = rootProject.file("keys/signing.properties")
val signing = Properties().apply {
    if (signingFile.exists()) signingFile.inputStream().use { load(it) }
}

fun option(name: String, fallback: String): String =
    providers.gradleProperty(name).getOrElse(fallback)

android {
    namespace = "dev.kiriketsuki.wuxiasurvivors"
    compileSdk = 35

    defaultConfig {
        applicationId = "dev.kiriketsuki.wuxiasurvivors"
        minSdk = 26
        // Android 15 is the newest system image here, so it is the newest behaviour we can test.
        targetSdk = 35
        versionCode = option("gameVersionCode", "1").toInt()
        versionName = option("gameVersionName", "0.0.0")
    }

    // build.mjs writes the web build and the icon layers here.
    sourceSets["main"].assets.directories.add("gen/assets")
    sourceSets["main"].res.directories.add("gen/res")

    signingConfigs {
        if (signingFile.exists()) {
            create("sideload") {
                storeFile = rootProject.file("keys/" + signing.getProperty("storeFile"))
                storePassword = signing.getProperty("password")
                keyAlias = signing.getProperty("alias")
                keyPassword = signing.getProperty("password")
            }
        }
    }

    buildTypes {
        release {
            // The APK does not need the commit id of the repository.
            vcsInfo.include = false
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
            signingConfig = signingConfigs.findByName("sideload")
        }
        debug {
            // One key for both types lets a debug build replace a release build and keep the save.
            signingConfig = signingConfigs.findByName("sideload") ?: signingConfigs["debug"]
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    lint {
        checkReleaseBuilds = false
    }
}
