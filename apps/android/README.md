# ТНавигатор для Android

Код интерфейса Kivy расположен в main.py в этой папке. Общий код и SVG берутся из ../../packages/core/ и ../../maps/. Для сборки сохраните весь монорепозиторий.

Из корня проекта установите зависимости командой `python -m pip install -r apps/android/requirements.txt` и откройте мобильный интерфейс командой `python -m apps.android.main`.

Для сборки APK запустите `buildozer -v android debug` из apps/android/ после подготовки среды по инструкции в корневом README.md.
