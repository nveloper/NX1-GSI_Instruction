# BlueFox NX1 — TrebleDroid GSI UI fixes (Magisk module)

> Installing the GSI first: [INSTALL.md](INSTALL.md) (English) · [INSTALL.ko.md](INSTALL.ko.md) (한국어)

Reproducible, reboot-proof fixes for the **BlueFox NX1 (MediaTek Helio G85 / MT6768, 540×1168, density 269)** running an
Android 17 TrebleDroid-based GSI (tested: EvoX). Everything is delivered as **one Magisk module** that installs
three *preinstalled static RROs* into `/system/product/overlay` plus a small boot script.

| Area | Problem on stock GSI | Fix |
|---|---|---|
| Display cutout | GSI has no cutout for the NX1's pill punch hole → status bar icons hidden behind it | framework-res overlay: real pill-shaped `config_mainBuiltInDisplayCutout` |
| Status bar | clock touches the rounded corner | `statusbar_extra_padding_start = 14` |
| Shade header (pulled-down status bar) | taller than the normal status bar, icons misaligned | SystemUI overlay: header heights = 56dp |
| Expanded Quick Settings | big clock sits behind the punch hole | SystemUI overlay: clock pushed below the pill, 25dp side padding |
| Lockscreen | lock icon small | SystemUI overlay: `lock_icon_padding` |
| Pixel Launcher | At a Glance tiny | Launcher overlay: larger smartspace text/icon |
| Pixel Launcher grid | "Medium" is always 4×6 → icons squeezed to 81 px, labels 15 px | separate module: launcher APK patched to 4×5 (icons 99 px, labels 22 px) |
| Private Compute Services | "keeps stopping" loop | disable `AstreaGrpcService` (needs AVF, which MT6768 lacks) |
| surfaceflinger | ~137 log lines/s, 25–50 % of one CPU core spent logging | `log.tag.surfaceflinger=S` |

> Display density stays **269** (stock). Nothing here changes density or font scale.

---

## 1. Prerequisites

* **Bootloader unlocked**, GSI flashed and booting. Everything here needs root and the GSI (§5.6 Pixel Weather could at most work on stock firmware if it declares `com.google.android.feature.PIXEL_EXPERIENCE` — untested); on a stock, locked NX1 none of the overlays, the launcher patch or the boot script can be applied (unprivileged RROs are rejected, `/system` is verified, Magisk needs a patched `init_boot`). Unlocking wipes the phone.
* PC: Windows with platform-tools (`adb`, `fastboot`) and Python 3 + `pip install pycryptodome`.
  No WSL, no Android SDK/aapt2 needed — the APKs are built by a pure-Python builder (`build_rro.py`).
* A backup of the stock `init_boot_a` partition (required for Magisk patching and recovery).

### Windows USB notes (only if you hit them)
* **adb does not see the phone although Windows does** → use the libusb backend:
  ```powershell
  $env:ADB_LIBUSB='1'; adb kill-server; adb start-server
  ```
* **fastboot does not see the bootloader (VID_0E8D&PID_201C)** while a libusb/WinUSB driver is bound: the device
  interface GUID must be the Android one. In an admin PowerShell, set `DeviceInterfaceGUIDs` of that device's
  `Device Parameters` registry key to `{F72FE0D4-CBCB-407D-8814-9ED673D0DD6B}` and replug.
* Random adb drops: disable USB selective suspend (`powercfg`, Power Options → USB settings).

## 2. Root with Magisk (v31.1)

On-device `system` cannot be remounted rw on this GSI (`shared_blocks` ext4, no `remount`), so the overlays are
injected by Magisk's systemless mount.

1. Install `Magisk-v31.1.apk` (GitHub topjohnwu/Magisk release).
2. Patch the **stock `init_boot_a`** image in the Magisk app (*Install → Select and Patch a File*) and pull the result.
3. Flash and reboot:
   ```powershell
   adb reboot bootloader
   fastboot flash init_boot_a magisk_patched-XXXX.img
   fastboot reboot
   ```
4. Open Magisk once; let it do its extra setup reboot.
5. Grant **Shell** superuser in Magisk (needed for the `su` commands below). Magisk's `su` lives at
   `/debug_ramdisk/su` on this GSI.

## 3. Build

```powershell
powershell -ExecutionPolicy Bypass -File .\build_all.ps1          # uses "python" on PATH
```
Produces `NX1FrameworkOverlay.apk`, `NX1SystemUIOverlay.apk`, `NX1LauncherOverlay.apk` and **`nx1_ui_overlays.zip`**.
The first run creates a signing key `rro_key.pem` (any key works; preinstalled overlays don't need platform signing).

## 4. Install

```powershell
adb push nx1_ui_overlays.zip /data/local/tmp/
adb shell "/debug_ramdisk/su -c 'magisk --install-module /data/local/tmp/nx1_ui_overlays.zip'"
adb reboot
```
(Or install the zip from the Magisk app → Modules.)

### Verify after boot
```powershell
adb shell "cmd overlay list | grep nx1"        # all three must show [x]
adb shell settings get system statusbar_extra_padding_start   # 14
adb shell wm density                                          # 269
adb shell getprop log.tag.surfaceflinger                      # S
```

### Uninstall
Magisk app → Modules → remove *NX1 UI overlays*, reboot. To undo the boot-script side effects:
`settings delete system statusbar_extra_padding_start`,
`pm enable com.google.android.as.oss/com.google.android.apps.miphone.astrea.grpc.AstreaGrpcService`.

---

## 5. What exactly is changed and why

### 5.1 Display cutout (`NX1FrameworkOverlay`, target `android`)
```
config_mainBuiltInDisplayCutout =
  M -80,18 L 80,18 A 38,38 0 0 1 80,94 L -80,94 A 38,38 0 0 1 -80,18 Z
```
Measured from a photo of the panel: pill ≈ 231 px wide, y ≈ 19–94 px on the 540×1168 screen.
The path is in pixels relative to the top-center: total width ±118 px (straight part ±80 + radius 38), y 18–94.
The status bar height follows the cutout bottom → 94 px = 56 dp at density 269, so the clock and icons sit
beside the pill at pill height. The GSI's emulated `cutout.emulation.hole` overlay is disabled by the boot script so
it doesn't fight this one.

### 5.2 SystemUI (`NX1SystemUIOverlay`, target `com.android.systemui`)
| Resource | Value | Effect |
|---|---|---|
| `qs_header_height`, `qs_header_row_min_height`, `shade_header_system_icons_height`, `large_screen_shade_header_min_height` | 56dp | pulled-down header = same height as the normal status bar (94 px) |
| `qqs_layout_margin_top` | 44dp | Quick-quick-settings start below the header |
| `qs_panel_padding_top` | 108dp | expanded QS: big clock lands **below** the pill (y ≈ 110–165 px) |
| `qs_panel_padding` | 25dp | left/right padding of the shade header (clock x ≈ 42 px) |
| `lock_icon_padding` | 30px | lockscreen lock icon |

Do **not** use `statusbar_extra_padding_top` — it shrinks the status-bar clock. The boot script deletes it.

### 5.3 Pixel Launcher (`NX1LauncherOverlay`, target `com.google.android.apps.nexuslauncher`)
| Resource | Stock | New |
|---|---|---|
| `enhanced_smartspace_text_size_title` | 18sp | 30sp |
| `enhanced_smartspace_text_size_small` | 14sp | 22sp |
| `enhanced_smartspace_icon_size` | 20dp | 32dp |

The launcher scales the workspace (and At a Glance with it) to ~72 % on this small 321×695 dp screen, hence the
large values.

### 5.4 Pixel Launcher 4×5 grid (separate module `nx1_launcher_grid`)
**Why 4×6 is forced:** the launcher (`GridOption$Companion`) keeps every `<GridSize>` of `res/xml/spec_row_count_4_col.xml` whose `minDeviceWidthPx`/`minDeviceHeightPx` fit the display and then takes the one with the most columns, then rows. In this build all three entries (4×4, 4×5, 4×6) have thresholds `0`, so 4×6 wins on every phone. With 6 rows a cell is only 104 px tall on this screen and the launcher shrinks icons to 81 px.

**Fix:** `patch_launcher_grid.py` sets `minDeviceHeightPx` of the 4×6 entry to 999999 inside the launcher's own APK (an RRO can't do it: overlaid launcher XML crashes it with `Invalid CellSpec found`), drops the old signature, zip-aligns stored entries and re-signs with APK Signature Scheme v2. The module puts it back at the **same path** (`/system/system_ext/priv-app/NexusLauncherRelease/`), so the package stays the system home + QuickStep provider.
```powershell
adb pull /system/system_ext/priv-app/NexusLauncherRelease/NexusLauncherRelease.apk nl.apk
python patch_launcher_grid.py nl.apk NexusLauncherRelease.apk 5
powershell -ExecutionPolicy Bypass -File .\make_launcher_module.ps1     # -> nx1_launcher_grid.zip
adb push nx1_launcher_grid.zip /data/local/tmp/
adb shell "/debug_ramdisk/su -c 'magisk --install-module /data/local/tmp/nx1_launcher_grid.zip'"
adb reboot
```
Verified after reboot: package accepted with the new signature (data kept), `TouchInteractionService` (QuickStep) running, no crashes, At a Glance working, `inv.numRows: 5`, cell 131 px, icon 99 px, label 22 px. The patched APK is Google's binary — build it from your own device, don't redistribute it. To revert: remove the *NX1 Pixel Launcher 4x5 grid* module and reboot.

### 5.5 Boot script (`service.sh`)
```sh
setprop log.tag.surfaceflinger S
until [ "$(getprop sys.boot_completed)" = 1 ]; do sleep 2; done
settings put system statusbar_extra_padding_start 14
settings delete system statusbar_extra_padding_top
cmd overlay disable com.android.internal.display.cutout.emulation.hole
pm disable com.google.android.as.oss/com.google.android.apps.miphone.astrea.grpc.AstreaGrpcService
```
* **Private Compute Services** (`com.google.android.as.oss`): `AstreaGrpcService` crashes with
  `NoClassDefFoundError: android.system.virtualmachine.VirtualMachineDescriptor` — the MT6768 has no AVF/pKVM.
  Only that one service is disabled; the rest of the app keeps working.
* **surfaceflinger log flood**: the Android 17 surfaceflinger and the vendor Mali GLES driver ask the
  Android 15-era vendor gralloc mapper (`/vendor/lib64/hw/mapper.mediatek.so`) for buffer metadata types it does not
  know (callers: `libGLES_mali.so`, `ScreenCaptureOutput::generateLuts`, `Layer::gatherBufferInfo`). It answers
  `UNSUPPORTED` and logs `Failed to get metadata. Mapper error: 7` ~137×/s. Measured surfaceflinger CPU:
  58–87 % of one core with the log, ~33 % without. The calls themselves cannot be removed without rebuilding the
  GSI or the vendor; muting the tag removes the formatting/logging cost. Side effect: other surfaceflinger logs are
  hidden too — `setprop log.tag.surfaceflinger ""` to debug.

### 5.6 Pixel Weather (`com.google.android.apps.weather`)
The GSI ships only `default-permissions_pixelweather.xml`, not the app. It can arrive through Play during setup and later disappear; Play then refuses to reinstall it ("Your device isn't compatible") because it gates by device model, even though the GSI declares `com.google.android.feature.PIXEL_EXPERIENCE`, so the app itself runs fine.

1. Download the arm64 bundle (`.apkm`) from APKMirror: *Pixel Weather → (arm64-v8a) (Android 15+) → Download APK Bundle*.
2. Verify the signer before installing — every inner APK must carry the same certificate as the one APKMirror lists (tested release 1.1.20261012.1003342600: SHA-256 `7751c458da05ba9100ad73926e3e50aae3ca63183c6aaeb21d225883439f8aa1`):
   ```powershell
   python apkcert.py pixel_weather.apkm
   ```
3. Install the splits, recording Play as installer:
   ```powershell
   Expand-Archive pixel_weather.apkm wx
   adb install-multiple -r -i com.android.vending (Get-ChildItem wx -Filter *.apk).FullName
   ```
It is a normal user app (survives reboots). Play auto-update is unlikely while Play reports the device incompatible — repeat the steps for new versions.

### 5.7 Battery findings and optional tweaks
Measured over 18 h on battery (1 h 48 m screen-on): 922 mAh of 3178 mAh. Screen-on ≈ 350 mAh/h, screen-off ≈ 17.5 mAh/h (0.55 %/h) with 83 % of screen-off time in deep Doze. CPU 45 °C, battery 33 °C, no crashes.
`dumpsys batterystats --charged` showed three avoidable drains:

| Source | Finding | Action |
|---|---|---|
| SystemUI `AudioIn` wakelock | EvoX "Now Playing" (`HybridMusicEngine`) records the mic 6 s at a time, also with the screen off | `adb shell settings put system now_playing_enabled 0` (re-enable in EvoX settings) |
| `com.android.devicelockcontroller` | financed-device check-in job runs into its 10-min timeout | package is *protected* (`pm disable-user` / component disable refused); `cmd appops set com.android.devicelockcontroller RUN_ANY_IN_BACKGROUND ignore` is the most that's allowed, effect uncertain (app is standby-EXEMPTED); impact is small (~20 min awake / 18 h) |
| `wlan0` wakeups (~3/min screen-off) | APF works (`mcast: DROP`), no VPN; remaining wakeups are unicast traffic | left as is |

The constant load average of ~16 comes from MediaTek Wi-Fi kernel threads (`hif_thread`, `main_thread`) counted in uninterruptible sleep; CPU is ~78 % idle, so it does not cost battery.

The appops setting is **reset on every reboot**. Make it stick with a Magisk boot script:
```sh
# as root (adb shell /debug_ramdisk/su), written with LF line endings
mkdir -p /data/adb/service.d
printf '#!/system/bin/sh\nuntil [ "$(getprop sys.boot_completed)" = 1 ]; do sleep 5; done\nsleep 20\ncmd appops set com.android.devicelockcontroller RUN_ANY_IN_BACKGROUND ignore\n' > /data/adb/service.d/nx1_devicelock.sh
chmod 755 /data/adb/service.d/nx1_devicelock.sh
```

### 5.8 Root hiding and Play Integrity
Root hiding for apps that do their own root detection (many banking apps):
```sh
# as root
magisk --sqlite "REPLACE INTO settings (key,value) VALUES('zygisk',1)"
magisk --sqlite "REPLACE INTO settings (key,value) VALUES('denylist',1)"
magisk --sqlite "REPLACE INTO denylist (package_name,process) VALUES('com.google.android.gms','com.google.android.gms')"
magisk --sqlite "REPLACE INTO denylist (package_name,process) VALUES('com.google.android.gms','com.google.android.gms.unstable')"
magisk --sqlite "REPLACE INTO denylist (package_name,process) VALUES('com.android.vending','com.android.vending')"
mkdir -p /data/adb/post-fs-data.d
printf '#!/system/bin/sh\nresetprop -n ro.debuggable 0\n' > /data/adb/post-fs-data.d/nx1_integrity.sh
chmod 755 /data/adb/post-fs-data.d/nx1_integrity.sh
```
Reboot. Add an app to the DenyList the same way if it refuses to run on a rooted phone.
The GSI exposes `ro.debuggable=1` although it is a `user` build, and it already reports `verifiedbootstate=green` and `flash.locked=1`.

**Play Integrity: BASIC passes only through the GSI's own built-in integrity option; DEVICE and STRONG fail, and modules cannot fix any of it.**
Enable the ROM's Play Integrity option (EvoX settings) to pass BASIC. Without it the verdict is *UNEVALUATED* everywhere (`deviceAttributes: {}`). DEVICE and STRONG stay out of reach because the TEE has no attestation key.
- TrustKernel KeyMint3 logs `ensure_keybox failed` on every attestation (`ATTESTATION_KEYS_NOT_PROVISIONED`, -74).
- The device uses Remote Key Provisioning. The GSI ships it disabled and with no server endpoint. Turning it on (`device_config put remote_key_provisioning_native enable_rkpd true`, `resetprop remote_provisioning.hostname remoteprovisioning.googleapis.com`) reaches Google, but the TEE refuses to build the CSR: `Device not authorized to make request TA call` (`vendor.trustkernel.rkp.uploaded=false`).
- Tried without effect: PlayIntegrityFork v19 (Pixel canary fingerprint, also with first API 32, `spoofProvider`, `spoofVendingSdk`) and TrickyStore 1.4.1 with its default AOSP software keybox. A leaked keybox is the only remaining route and is not covered here.

Consequence: apps that require DEVICE or STRONG integrity refuse to work. One example is the Claude app, which reports that it was "not installed from Play" even though the installer is Play. Whether the TEE key was lost during unlocking or never existed on this unit is not known; a backup of the stock TEE-related partitions would be needed to tell.

---

## 6. How the overlays work (for porting to other devices)

* **Why not a normal overlay app?** SystemUI/framework declare no `<overlayable>`, so an RRO installed in `/data` is
  rejected unless platform-signed. Overlays **preinstalled** on `/product/overlay` are trusted regardless of
  signature — Magisk mounts them there systemlessly.
* **Why `isStatic="true"`?** Static preinstalled overlays are enabled automatically at every boot and can't be
  toggled off by accident. Without it they show up disabled after reboot.
* **Why not `cmd overlay fabricate`?** Fabricated overlays only accept data types 16–31 (no dimensions) and are lost
  on reboot.
* `build_rro.py` writes a minimal APK by hand: binary `AndroidManifest.xml`
  (`<overlay targetPackage=… priority=10 isStatic=true>`), a `resources.arsc` with `dimen`/`string` entries
  (stored, 4-byte aligned) and an APK Signature Scheme v2 block.
  Usage: `python build_rro.py out.apk <target.pkg> <overlay.pkg> dimen/NAME=12dp string/NAME=text ...`
* Finding resource names: `python dimens.py <app.apk> <regex>` lists dimens of an APK;
  `python axml_dump.py <app.apk> res/layout/x.xml` dumps compiled XML with resolved names.

### Known limits
* **Launcher XML can't be overlaid.** Replacing a Pixel Launcher XML (e.g. `spec_handheld_workspace_cell_4_col.xml`) via an RRO crashes it (`Invalid CellSpec found` — custom attribute IDs in an overlay XML don't resolve, every value reads as 0). Icon size is limited by cell height anyway; the real fix is fewer rows (§5.4).
* Raising display density does not help the launcher: rows stay 6 and icons get smaller (tested at 300).
* Calls/VoLTE/IMS are carrier/vendor territory and not touched here.

## 7. Tips when driving the device over adb
* After `adb root`, adbd runs as `u:r:su:s0` and `cmd`/`settings`/`pm` fail with *Failed transaction*
  (SELinux denies fd use). Run `adb unroot` first; use `/debug_ramdisk/su -c` for root-only actions.
* PowerShell mangles `$(...)`, `[`, `{` inside `adb shell "..."`. Push a `.sh` file and run it
  (`sed -i 's/\r$//'` first to strip CRLF).
