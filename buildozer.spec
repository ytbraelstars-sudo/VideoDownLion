[app]
title = VideoDownLion
package.name = videodownlion
package.domain = org.videodownlion
source.dir = .
source.include_exts = py,png,jpg,html,css,js
version = 1.0
icon.filename = %(source.dir)s/logo.png
orientation = portrait
fullscreen = 1
requirements = python3,kivy,pyjnius,android,urllib3,certifi
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.sdk_build_tools_version = 33.0.2
android.minapi = 21
android.ndk_api = 21
android.accept_sdk_license = True
android.archs = arm64-v8a
android.build_tools_version = 33.0.2
entrypoint = main.py

[buildozer]
log_level = 2
warn_on_root = 1
