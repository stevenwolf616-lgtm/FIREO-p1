[app]

# Title of your application
title = FIREO

# Package name
package.name = fireo

# Package domain (needed for android/ios packaging)
package.domain = org.fireo

# Source code where the main.py live
source.dir = .

# Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,jpeg,wav,ogg,ttf

# Application versioning
version = 0.1

# Application requirements
requirements = python3,pygame

# Supported orientation (one of landscape, sensorLandscape, portrait or all)
orientation = landscape

# Indicate if the application should be fullscreen or not
fullscreen = 1

# Permissions
android.permissions = INTERNET

# Target Android API, should be as high as possible.
android.api = 33

# Minimum API your APK / AAB will support.
android.minapi = 21

# Android build-tools version to use
android.build_tools_version = 33.0.2

# Android NDK version to use
android.ndk = 25b

# Automatically accept SDK license agreements
android.accept_sdk_license = True

# The Android archs to build for
android.archs = arm64-v8a, armeabi-v7a

# Enables Android auto backup feature (Android API >=23)
android.allow_backup = True

[buildozer]

# Log level (0 = error only, 1 = info, 2 = debug (with command output))
log_level = 2

# Display warning if buildozer is run as root (0 = False, 1 = True)
warn_on_root = 1
