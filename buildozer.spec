[app]
title = Shahid Downloader
package.name = shahiddownloader
package.domain = com.shahiddesign
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.0
requirements = python3,kivy,yt-dlp,requests,urllib3,certifi,pillow
icon.filename = %(source.dir)s/logo.png
presplash.filename = %(source.dir)s/logo.png
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 21
android.archs = arm64-v8a
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
