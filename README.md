# BlueFox NX1 GSI Installation Guide

**English** | [한국어](README.ko.md)

How to run a Generic System Image (GSI) on the **BlueFox NX1**, and what we found along the way.
Everything here was done and verified on two real units (US `B1USA` and EU `EEA` firmware) in December 2026.

The NX1 has no custom ROM and no public stock firmware.
This repo records the whole path from a locked stock phone to a daily-usable Evolution X GSI with root,
so anyone with the same phone can follow it.

## Documents

| Document | Contents |
|---|---|
| [INSTALL.md](INSTALL.md) | Bootloader unlock → backup → GSI flash → Magisk root → LG U+ VoLTE |
| [UI_FIXES.md](UI_FIXES.md) | Magisk module for GSI UI problems on this screen (punch hole, status bar, launcher grid, ...), battery analysis, Play Integrity findings |

Start with INSTALL, then apply UI_FIXES.

## Device

| Item | Value |
|---|---|
| SoC | MediaTek MT6768 (Helio G85 class) |
| Stock OS | Android 15, vendor API `202404`, no VNDK |
| Treble | yes, arm64, A/B, Virtual A/B |
| Screen | 540×1168, density 269, pill-shaped punch hole |
| Firmware variants | `BF001` (B1USA), `BF001_EEA` — images are not interchangeable |

## Result

Tested GSI: [Evolution X 12.4 (Android 17)](https://github.com/Doze-off/EvoX_treble/releases), arm64 with GApps, rooted with Magisk v31.1.

| Area | Status |
|---|---|
| Boot, display, touch, Wi-Fi, camera | Works |
| Calls / VoLTE (LG U+) | Setup documented (Treble IMS settings, APNs); result on the GSI not yet confirmed; SIM 2 VoLTE may not work |
| Battery | Close to stock: 0.55 %/h screen off, 83 % deep Doze |
| UI on this screen | Needs the UI fix module (punch hole, shade header, 4×5 launcher grid) |
| Play Integrity | BASIC passes with the ROM's built-in option; DEVICE and STRONG fail (no attestation key in the TEE) |
| Lost stock apps | MediaTek camera, FM, Engineer Mode, scheduled power on/off, IR remote, MiraVision, DuraSpeed |
| DSU | Not available; flash the GSI directly |

## Repository files

| File | Purpose |
|---|---|
| `build_all.ps1` | Builds the overlay APKs and the Magisk module zip |
| `build_rro.py`, `sign_v2.py` | Pure-Python RRO APK builder and APK Signature Scheme v2 signer |
| `make_module.ps1` | Packs the UI overlay Magisk module |
| `patch_launcher_grid.py`, `make_launcher_module.ps1` | Patches Pixel Launcher to a 4×5 grid and packs it as a module |
| `dimens.py`, `axml_dump.py` | Look up resource names in APKs |
| `apkcert.py` | Prints APK signing certificates (to verify downloads) |

No signing keys, APKs, firmware images or Google binaries are included. Build them from your own device.

## Disclaimer

Unlocking wipes the phone.
Without your own backup there is no way back to stock. You do this at your own risk.
