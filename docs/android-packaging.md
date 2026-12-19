# Android packaging findings from the original v1.4 APK

These findings were checked against the user-provided original APK, not inferred from the recovered Python source alone.

## Confirmed runtime

- The APK contains `lib/arm64-v8a/libpython3.14.so` and `lib/armeabi-v7a/libpython3.14.so`.
- It also contains the python-for-android/Kivy runtime libraries, including `libmain.so`, `libpybundle.so`, and SDL2 libraries.
- The DEX files include the Kivy `org.kivy.android.PythonActivity` launcher and `org.kivy.LAUNCH` intent action.
- `assets/private.tar` contains the top-level `main.pyc`, catalog snapshots, and the recovered `h3vr2save` modules.
- The original Python-for-Android environment records `P4A_MINSDK=24` and landscape orientation.

## Packaging consequence

The Android replacement must preserve the Kivy/python-for-android runtime and execute the top-level `main.py` entry point. It should not be rebuilt as a PySide6 desktop app. The recovered `h3vr2save/app.py` is marked incomplete and refers to UI modules that are not present in the recovered module set; it is not the entry point evidenced by the APK's Kivy launcher.

For Quest 3, the first target should be the original arm64-v8a runtime. Keep the original APK untouched as the rollback copy. Reuse the original catalog assets and Android integration dependencies only after confirming their exact recipes and permissions.

## Not yet confirmed

- Exact original python-for-android / Buildozer version and complete recipe list.
- The complete Gradle/manifest configuration and signing setup.
- Whether every original dependency can be rebuilt from source today.
- Quest installation and save-folder access behavior of a replacement build.

## Preserved desktop helper

The recovered `h3vr2save/app.py` is a separate PySide6 desktop helper and is not the Kivy Android launcher. Its decompiled source contains an invalid placeholder expression. The packaging script therefore preserves the original APK's `h3vr2save/app.pyc` bytecode instead of compiling that damaged source; the actual top-level Kivy `main.py` and the reviewed Android modules are compiled from recovered source.
