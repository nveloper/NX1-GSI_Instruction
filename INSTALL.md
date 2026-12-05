# BlueFox NX1: bootloader unlock → EvoX GSI → Magisk

**English** | [한국어](INSTALL.ko.md)

Step-by-step guide, reproduced on two NX1 units (US `B1USA` and EU `EEA` firmware) in December 2026.
After this guide, apply the UI fixes in [UI_FIXES.md](UI_FIXES.md).

> **Read first**
> * Unlocking **wipes all data** on the phone.
> * Once `super` is overwritten you need a backup or the stock firmware for your variant to go back. Make the backup
>   in §3 first.
> * **Play Integrity**: BASIC passes only through the GSI's own built-in integrity option; DEVICE and STRONG fail, so apps
>   that require them will not run. Magisk modules do not help. See §9.
> * Everything is done from a Windows PC. Linux works too; skip the Windows driver notes.

## 1. Device facts

| Item | Value |
|---|---|
| SoC | MediaTek Helio G85 class, MT6768 (BROM HW code `0x707`) |
| Stock OS | Android 15 (`AP3A.240905.015.A2`), vendor API `202404`, no VNDK |
| Treble | yes, arm64 |
| Partitions | A/B (stock runs on `_a`), dynamic partitions, Virtual A/B with compression |
| vbmeta | `vbmeta`, `vbmeta_system`, `vbmeta_vendor` (all A/B) |
| Boot | `boot`, `init_boot` (root patches go here), `vendor_boot` (holds recovery) |
| Screen | 540×1168, density 269, pill-shaped punch hole |
| Battery | power profile 3178 mAh |

Firmware variants seen: `BF001` (B1USA) and `BF001_EEA`. Images from one variant are **not** interchangeable with the
other; dump what you need from your own unit.

## 2. Tools

* [platform-tools](https://developer.android.com/tools/releases/platform-tools) (`adb`, `fastboot`)
* Python 3 + `pip install pycryptodome` (for the build scripts in this repo)
* Optional, for partition dumps: [mtkclient](https://github.com/bkerler/mtkclient) in its own virtualenv, plus
  [UsbDk](https://github.com/daynix/UsbDk) on Windows
* The GSI: [Doze-off/EvoX_treble releases](https://github.com/Doze-off/EvoX_treble/releases), **arm64, with GApps**
  (tested: Evolution X 12.4, Android 17, tag `2026-12-01`). Android 16 builds also match this vendor.
* [Magisk](https://github.com/topjohnwu/Magisk/releases) (tested v31.1)

### Windows USB notes
| Mode | USB ID | Problem | Fix |
|---|---|---|---|
| Android (adb) | `0E8D:201C` | Windows sees the phone, `adb devices` is empty | `$env:ADB_LIBUSB='1'; adb kill-server; adb start-server`; disable USB selective suspend if adb drops |
| Bootloader (fastboot) | `0E8D:201C` | `fastboot devices` empty while a libusb/WinUSB driver (e.g. installed by Zadig/libwdi) is bound | admin PowerShell, then replug: `Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Enum\USB\VID_0E8D&PID_201C\<instance>\Device Parameters' -Name DeviceInterfaceGUIDs -Type MultiString -Value '{F72FE0D4-CBCB-407D-8814-9ED673D0DD6B}'`. Reverts when the driver is reinstalled; re-apply. Google's `android_winusb.inf` has no entry for this ID. |
| fastbootd | `18D1:4EE0` | not found after `fastboot reboot fastboot` | install Google USB driver (`android_winusb.inf`), replug |
| BROM (mtkclient) | `0E8D:0003` | default libusb backend "Access denied", USB I/O errors on long reads | mtkclient falls back to UsbDk; use a rear USB 2.0 port without hub; read big partitions in pieces (§3) |
| Preloader | `0E8D:2000` | no driver, mtkclient can't use it | use BROM instead |

## 3. Backup (recommended)

Before unlocking, dump at least the per-device partitions with mtkclient. They hold IMEI and calibration data and
cannot be taken from another unit.

Enter BROM: start the mtkclient command first, then with the phone **powered off** hold **Volume Up + Volume Down**
and plug in USB. The screen stays black in BROM.

```powershell
python mtk.py printgpt
python mtk.py r nvram,nvdata,nvcfg,protect1,protect2,proinfo,persist,seccfg nvram.bin,nvdata.bin,nvcfg.bin,protect1.bin,protect2.bin,proinfo.bin,persist.bin,seccfg.bin
python mtk.py r vbmeta_a,vbmeta_system_a,vbmeta_vendor_a,init_boot_a,boot_a,vendor_boot_a vbmeta_a.bin,vbmeta_system_a.bin,vbmeta_vendor_a.bin,init_boot_a.bin,boot_a.bin,vendor_boot_a.bin
```
`super` is 9 GB (`0x240000000`). If the connection drops, read it in 256 MB pieces and join them:
```powershell
python mtk.py ro super 0x0 0x10000000 super.part00      # next: 0x10000000, 0x20000000, ... 36 pieces
```
Check the joined file size against the GPT and that offset `0x1000` holds the LP metadata magic `67446c61`.
Record SHA-256 of every file. **Have only one NX1 connected**: BROM does not report a serial, so compare hashes to
make sure a dump came from the unit you meant.

## 4. Unlock the bootloader

1. Settings → About phone → tap *Build number* 7× → Developer options → enable **OEM unlocking** and **USB debugging**.
   Check: `adb shell getprop sys.oem_unlock_allowed` → `1`.
2. Back up your apps and data (unlocking wipes them). Without root only APKs can be pulled (`pm path <pkg>`); use each
   app's own export for data (OTP, VPN configs, ...).
3. ```powershell
   adb reboot bootloader
   fastboot devices                 # empty on Windows? see §2
   fastboot flashing unlock         # confirm with Volume Up on the phone
   fastboot getvar unlocked         # yes
   ```

## 5. Flash the GSI

```powershell
fastboot getvar current-slot                                   # a
fastboot --disable-verity --disable-verification flash vbmeta_a vbmeta_a.bin
fastboot --disable-verity --disable-verification flash vbmeta_system_a vbmeta_system_a.bin
fastboot reboot fastboot                                       # fastbootd; replug if needed (§2)
fastboot getvar is-userspace                                   # yes
fastboot getvar snapshot-update-status                         # none
fastboot delete-logical-partition product_a                    # system_a is 785 MB, the GSI ~4 GB
fastboot erase system_a
fastboot flash system_a system.img                             # sent as 16 sparse chunks, ~2.5 min
fastboot -w                                                    # "raw"/"cache" warnings are harmless
fastboot reboot
```
* Use `vbmeta` images from **your own unit** (§3). One unit was flashed with the other variant's `vbmeta_a`; it boots
  because verification is disabled, but your own copy is the clean choice. Google's empty `vbmeta.img` also works.
* Do not touch `boot`, `init_boot`, `vendor_boot`, `vbmeta_vendor`, modem or `nv*` partitions.
* Do **not** relock the bootloader.
* "fetch super unknown command" during flashing is harmless.

Result: Evolution X 17.0 v12.4, Android 17. EvoX reports a stock fingerprint, `locked` and `green` although the
bootloader is unlocked.

## 6. Root with Magisk

1. Get the stock `init_boot_a` of **your** unit (from §3, or dump it now with `python mtk.py r init_boot_a init_boot_a.img`
   in BROM). Verify its SHA-256; an image from another unit or a previously patched one will not do.
2. Copy `init_boot_a.img` and `Magisk-v31.1.apk` to the phone, install Magisk, *Install → Select and Patch a File*.
3. ```powershell
   adb pull /sdcard/Download/magisk_patched-XXXX.img
   adb reboot bootloader
   fastboot flash init_boot_a magisk_patched-XXXX.img
   fastboot reboot
   ```
4. Open Magisk once (it reboots), grant Shell superuser. `su` is at `/debug_ramdisk/su`.

### adb shell quirks on this GSI
* `pm`, `am`, `wm`, `settings`, `cmd` fail with `Failed transaction (2147483646)` and logcat shows
  `translate fd failed`: binder cannot pass adb's stdio. Redirect it:
  `cmd overlay list </dev/null >/data/local/tmp/o.txt 2>&1; cat /data/local/tmp/o.txt`
* After `adb root` the same commands fail for a different reason (adbd runs as `u:r:su:s0`, SELinux blocks fd use).
  Run `adb unroot` and use `/debug_ramdisk/su -c` instead.

## 7. UI fixes

Build and install the Magisk modules from [UI_FIXES.md](UI_FIXES.md): punch-hole cutout, status bar and shade header,
4×5 launcher grid, Private Compute Services crash, surfaceflinger log flood, Pixel Weather, battery tweaks.

## 8. Calls (VoLTE) on LG U+ (Korea) — reference, not applied

The IMS patch was not applied in this guide. The notes below are what was found while researching it.

The stock MediaTek IMS app (`com.mediatek.ims`), phone service (`MtkTeleService`) and MediaTek telephony
framework live in `system`/`system_ext` and are replaced by the GSI. The vendor IMS daemons stay.

* On TrebleDroid-based GSIs this is usually done in Settings → Treble settings → IMS features: install the MediaTek IMS APK, enable *Request IMS network*.
  Leave *Force 4G calling* off at first. Set the IMS app's battery use to unrestricted and reboot.
* Stock APNs (all MCC 450 / MNC 06, IPv4/IPv6, no MVNO fields, also used by MVNO SIMs). Add them if missing:

| Name | APN | Type | Note |
|---|---|---|---|
| LGU | internet.lguplus.co.kr | default,supl | |
| LGU IMS | ims | ims,mms | MMSC `http://omammsc.uplus.co.kr:9084` |
| LGU Tethering | tethering.lguplus.co.kr | dun | roaming protocol IP |
| LGU Emergency | emergency.lguplus.co.kr | emergency | hidden in UI |
| LGU IA | (empty) | ia | hidden in UI |

* LG U+ has no 3G voice and no CDMA, so a working call means VoLTE works.
* Calls go out but incoming calls are missed: set the IMS APN's `profile_id` to 2
  ([TrebleDroid issue #200](https://github.com/TrebleDroid/treble_experimentations/issues/200)).
* SIM 2 VoLTE may not work: stock uses MediaTek dual IMS (`persist.vendor.mims_support=2`), which the GSI lacks.

## 9. Known limits

| Area | Status |
|---|---|
| Play Integrity | **BASIC passes** when enabled with the GSI's own built-in Play Integrity option (EvoX settings). **DEVICE and STRONG fail**: the TEE (TrustKernel KeyMint) has no attestation key (`ensure_keybox failed`, -74) and refuses remote key provisioning. Modules (PlayIntegrityFork, TrickyStore) do not work. Details: UI_FIXES §5.8 |
| VoLTE | Not applied (§8) |
| Lost stock apps | MediaTek camera (GSI camera works through the vendor HAL), FM, Engineer Mode, scheduled power on/off, IR remote app, MiraVision, DuraSpeed |
| GPS | MediaTek LPPe/assistance services are gone; first fix may be slower |
| Battery | no problem: 0.55 %/h screen off, 83 % in deep Doze (UI_FIXES §5.7) |
| DSU | not available on this firmware; test GSIs by flashing |

## 10. Going back to stock

Flash your own backups from §3 in the bootloader:
```powershell
fastboot flash vbmeta_a vbmeta_a.bin
fastboot flash vbmeta_system_a vbmeta_system_a.bin
fastboot flash init_boot_a init_boot_a.bin
fastboot flash super super_full.img
fastboot -w
```
Without a `super` backup you need the stock firmware for your exact variant.
