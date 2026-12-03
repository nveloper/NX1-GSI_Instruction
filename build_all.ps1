# Builds the three overlay APKs and the Magisk module zip (nx1_ui_overlays.zip).
# Requires Python 3 with pycryptodome:  pip install pycryptodome
param([string]$Python = "python")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path)

# 1) framework-res: pill-shaped cutout matching the physical punch hole (540x1168 panel)
& $Python build_rro.py NX1FrameworkOverlay.apk android com.nx1.overlay.framework `
  "string/config_mainBuiltInDisplayCutout=M -80,18 L 80,18 A 38,38 0 0 1 80,94 L -80,94 A 38,38 0 0 1 -80,18 Z"

# 2) SystemUI: shade header height = status bar height, clock below the pill, lock icon
& $Python build_rro.py NX1SystemUIOverlay.apk com.android.systemui com.nx1.overlay.systemui `
  dimen/lock_icon_padding=30px `
  dimen/qs_header_height=56dp dimen/qs_header_row_min_height=56dp `
  dimen/shade_header_system_icons_height=56dp dimen/large_screen_shade_header_min_height=56dp `
  dimen/qqs_layout_margin_top=44dp dimen/qs_panel_padding_top=108dp dimen/qs_panel_padding=25dp

# 3) Pixel Launcher: bigger At a Glance (smartspace)
& $Python build_rro.py NX1LauncherOverlay.apk com.google.android.apps.nexuslauncher com.nx1.overlay.launcher `
  dimen/enhanced_smartspace_text_size_title=30sp dimen/enhanced_smartspace_text_size_small=22sp `
  dimen/enhanced_smartspace_icon_size=32dp

# 4) pack the Magisk module
& powershell -ExecutionPolicy Bypass -File .\make_module.ps1

# 5) optional: Pixel Launcher with Medium grid = 4x5 (separate module).
#    Needs the device's stock launcher:  adb pull /system/system_ext/priv-app/NexusLauncherRelease/NexusLauncherRelease.apk nl.apk
if (Test-Path nl.apk) {
  & $Python patch_launcher_grid.py nl.apk NexusLauncherRelease.apk 5
  & powershell -ExecutionPolicy Bypass -File .\make_launcher_module.ps1
}
