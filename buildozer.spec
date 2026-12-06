[app]

title = FIREO
package.name = fireo
package.domain = org.fireo
source.dir = .
source.include_exts = py,png,jpg,jpeg,bmp,webp,json
version = 0.1
requirements = python3==3.10.12,pygame
orientation = landscape
fullscreen = 1
android.permissions =
android.api = 33
android.minapi = 21
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True

[buildozer]

log_level = 2
warn_on_root = 1
