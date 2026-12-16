"""Buildozer bootstrap. The mobile UI lives under apps/android."""
from apps.android.main import CampusApp

if __name__ == '__main__':
    CampusApp().run()
