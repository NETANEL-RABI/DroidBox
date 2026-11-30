# DroidBox

DroidBox is a Windows desktop manager for Google's Android Emulator. It provides a Hebrew GUI to install the Android SDK engine, start a virtual Android device, choose an APK, and install it with ADB.

## Features
- Downloads Google's official Android command-line tools.
- Installs ADB, Android Emulator, Android 35 platform and Google APIs x86_64 system image.
- Creates a Pixel 6 virtual-device profile.
- Starts the Android emulator in its own device window.
- Installs selected APK files with `adb install -r`.
- Builds a standalone Windows GUI EXE using GitHub Actions.

## First run
1. Download the `DroidBox-Windows` artifact from the repository's Actions tab.
2. Extract it and run `DroidBox.exe`.
3. Click **התקנת מנוע Android**. The official tools and system image are downloaded on first run; several GB of space and internet are required.
4. Click **הפעלת טלפון וירטואלי**.
5. Select an APK and click **התקנת APK במכשיר**.

## Requirements
- Windows 10/11 64-bit.
- Hardware virtualization enabled in BIOS/UEFI.
- Several GB of free disk space and internet access for initial setup.
- Emulator acceleration depends on compatible CPU and Windows hypervisor configuration.

## Engine distribution
DroidBox downloads the official Google SDK components directly on first setup rather than embedding the multi-GB Android system image inside the EXE. This keeps the Windows application small and avoids repackaging Google's system image.
