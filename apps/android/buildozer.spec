[app]
title = ТНавигатор
package.name = campusnavigator
package.domain = ru.campus
source.dir = ../..
source.include_exts = py,svg,png
icon.filename = ../../assets/TNavigator.png
source.exclude_dirs = apps/desktop,preview,old_version,venv,tests,unikfoto,bin,.github,.venv,__pycache__,packages/storage
source.exclude_patterns = file_editor.py,Navigator.py,packages/core/geometry.py,packages/core/pathfinding.py,packages/core/models.py
version = 1.2.1
requirements = python3,kivy==2.3.1
orientation = portrait, landscape, landscape-reverse
fullscreen = 0
android.api = 35
android.minapi = 26
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.debug_artifact = apk
[buildozer]
log_level = 2
warn_on_root = 1
