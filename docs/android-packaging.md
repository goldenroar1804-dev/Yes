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

## First CI build result

The first end-to-end packaging run completed successfully as GitHub Actions run `50446456391`. The generated artifact is `H3VR2-SaveEditor-v1.4-Quest3`, 38,135,323 bytes, SHA-256 `29217836163e66bd303354ffaa358648e5d8a10280aff67f9009cc114b442923`. `apksigner verify`, `zipalign -c`, and `aapt dump badging/permissions` all passed. Static inspection confirmed package `org.footlong.h3vr2saveeditor`, min SDK 24, target SDK 34, Kivy `org.kivy.android.PythonActivity` launch activity, landscape orientation, arm64-v8a native code, `MANAGE_EXTERNAL_STORAGE`, and Shizuku API permission. The APK is debug-signed with a generated CI key and is not an update for an original-publisher-signed installation. No Quest 3 install or real-save test has been performed yet.

## Latest build with startup smoke test

The latest end-to-end build is GitHub Actions run `50446653514`. The APK's private archive passed a headless smoke test importing 16 modules, including the top-level `main` Kivy entry point. The complete regression suite passed 26 tests, including synthetic inventory and store-price save round-tripping with pre-edit backup verification. APK signature verification, zip alignment, and manifest inspection all passed. Artifact size: 38,126,849 bytes. SHA-256: `cf7ecb586022b3812feb5fb909504407932f81954ee91cd3f2b0a0d5ed86e774`. Still awaiting installation and testing on Quest 3 with a copied real save.

## Latest artifact after SAF cache repair

The latest build is CI run `50446810982` (run number 7). The regression suite passed 28 tests; the compiled private archive smoke test imported 16 modules including `main`; APK alignment, signature verification, and manifest inspection passed. The artifact is 38,137,190 bytes with SHA-256 `6d37a53cb73a8efbf1de17e94511ef5ece55bcc865fc485b49a7c9e1a8093f8e`. It remains a debug-signed test build and has not been installed on Quest 3.

## Latest verified build (run #36)

GitHub Actions run [50447736864](https://github.com/goldenroar1804-dev/Yes/actions/runs/50447736864) succeeded. The regression suite passed 42 tests. The APK's packaged private archive smoke test imported 16 modules, including `main`, and loaded catalog `20261203O` with 751 items and 23 flags. APK signature verification, zip alignment, and manifest inspection all passed. Artifact archive SHA-256: `fc01d6b4eb8de7563eec7722ce627e5225c30cb9e08fe29fc2077a52a9d946ed`. This is a debug-signed test build and still needs physical Quest 3 installation and copied-save validation.

## Latest checksum-bearing artifact (run #43)

GitHub Actions run [50447902290](https://github.com/goldenroar1804-dev/Yes/actions/runs/50447902290) completed successfully. The downloadable artifact contains `H3VR2-SaveEditor-v1.4-Quest3.apk` and `SHA256SUMS.txt`. APK size: 38,264,124 bytes. APK SHA-256: `014f5565f4dd0f77495110ba0316dba93f555b8dca81f49aa14abe8038eae757`. Artifact archive SHA-256: `e83e2bd6377240ed507f835755d5e3404cdbbddba6566325c8ddda05f6db4f8b`. Regression suite: 42 passed; packaged startup imports 16 modules and loads catalog `20261203O` (751 items, 23 flags). Signature verification, zip alignment, and manifest inspection passed. Physical Quest 3 installation and copied-save verification remain outstanding.
