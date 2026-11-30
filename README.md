# DroidBox

DroidBox is a Windows desktop manager for Google's Android Emulator. It provides a Hebrew GUI to install the Android SDK engine, start a virtual Android device, choose an APK, and install it with ADB.

## Features
- Downloads and installs Temurin JDK 17 automatically when needed, isolated from any older Java version on the PC.
- Downloads Google's official Android command-line tools.
- Installs ADB, Android Emulator, Android 35 platform and Google APIs x86_64 system image.
- Creates a Pixel 6 virtual-device profile.
- Starts the Android emulator in its own device window.
- Installs selected APK files with `adb install -r`.
- Shows live download percentages and streams Android SDK installation output into the activity log.
- Configures Java to use Windows' trusted root certificates and system proxy settings.
- Tries the secure HTTPS connection to Google's SDK repository first; only after failure, it asks before retrying with the less-secure `--no_https` compatibility option.
- Builds a standalone Windows GUI EXE using GitHub Actions.

## First run
1. Download the `DroidBox-Windows` artifact from the repository's Actions tab.
2. Extract it and run `DroidBox.exe`.
3. Click **התקנת מנוע Android**. DroidBox first downloads its own Java 17 runtime if needed, then downloads the official Android tools and system image. Internet access and several GB of free space are required.
4. Click **הפעלת טלפון וירטואלי**.
5. Select an APK and click **התקנת APK במכשיר**.

## Requirements
- Windows 10/11 64-bit.
- Hardware virtualization enabled in BIOS/UEFI.
- Several GB of free disk space and internet access for initial setup (including the Java 17 download).
- Emulator acceleration depends on compatible CPU and Windows hypervisor configuration.

## Java runtime
DroidBox downloads Microsoft Build of OpenJDK 17 first, with Adoptium as a fallback, and keeps the runtime in its own application data folder. It explicitly uses this Java version for Android SDK tools, without changing the Java version installed elsewhere on Windows.

## Engine distribution
DroidBox downloads the official Google SDK components directly on first setup rather than embedding the multi-GB Android system image inside the EXE. This keeps the Windows application small and avoids repackaging Google's system image.
