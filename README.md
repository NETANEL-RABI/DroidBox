# DroidBox

DroidBox is a Windows desktop starter for running Android APKs in a real Android Emulator.

## Important
The Android Emulator is Google's official emulator. To keep the Windows installer small and respect Google's SDK distribution terms, DroidBox downloads the official SDK command-line tools, emulator, platform-tools and Android system image on first setup. Expect several GB of downloads. A compatible PC with hardware virtualization enabled is required.

## Build
Use the **Build DroidBox for Windows** workflow in GitHub Actions. Download the `DroidBox-Windows` artifact.

## Run
1. Launch `DroidBox.exe`.
2. Click **Install Android Engine** and wait for the first-time download.
3. Click **Start Emulator**.
4. Choose an APK and click **Install APK**.

## Requirements
Windows 10/11 64-bit, internet for first-time setup, several GB free disk space, and CPU virtualization enabled in BIOS/UEFI. Emulator acceleration depends on Windows hypervisor support and drivers.

## Notes
This is an initial MVP. The app manages the official Android SDK tools; it does not bundle Google's multi-GB system image in the EXE.
