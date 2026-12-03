# Packs the NX1 overlay APKs into a Magisk module zip (nx1_ui_overlays.zip).
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$m = Join-Path $here "module"
Remove-Item -Recurse -Force $m -ErrorAction SilentlyContinue
foreach ($n in "NX1FrameworkOverlay","NX1SystemUIOverlay","NX1LauncherOverlay") {
  $d = Join-Path $m "system\product\overlay\$n"
  New-Item -ItemType Directory -Force $d | Out-Null
  Copy-Item (Join-Path $here "$n.apk") $d
}
$lf = { param($p,$t) [IO.File]::WriteAllText($p, ($t -replace "`r`n","`n")) }
& $lf (Join-Path $m "module.prop") @"
id=nx1_ui_overlays
name=NX1 UI overlays (punch-hole cutout, shade header, lock icon)
version=v1
versionCode=1
author=nx1-gsi
description=BlueFox NX1 on TrebleDroid GSI: pill cutout + SystemUI shade header/lock icon fixes
"@
& $lf (Join-Path $m "service.sh") @"
#!/system/bin/sh
# A17 SF/Mali ask the A15 vendor mapper for unknown metadata -> "Mapper error: 7"
# logged ~137x/s; the logging alone costs ~25-50% of one CPU core. Silence SF logs.
setprop log.tag.surfaceflinger S
# keep status bar clock off the rounded corner and drop the clock-shrinking padding
until [ "`$(getprop sys.boot_completed)" = 1 ]; do sleep 2; done
settings put system statusbar_extra_padding_start 14
settings delete system statusbar_extra_padding_top
cmd overlay disable com.android.internal.display.cutout.emulation.hole
# MT6768 has no AVF (android.system.virtualmachine); Private Compute Services'
# AstreaGrpcService crash-loops on it ("keeps stopping"). Disable only that service.
pm disable com.google.android.as.oss/com.google.android.apps.miphone.astrea.grpc.AstreaGrpcService
"@
New-Item -ItemType Directory -Force (Join-Path $m "META-INF\com\google\android") | Out-Null
& $lf (Join-Path $m "META-INF\com\google\android\update-binary") @"
#!/sbin/sh
umask 022
ui_print() { echo "`$1"; }
OUTFD=`$2
ZIPFILE=`$3
. /data/adb/magisk/util_functions.sh
install_module
exit 0
"@
& $lf (Join-Path $m "META-INF\com\google\android\updater-script") "#MAGISK`n"
$zip = Join-Path $here "nx1_ui_overlays.zip"
Remove-Item $zip -ErrorAction SilentlyContinue
Add-Type -AssemblyName System.IO.Compression.FileSystem
$z = [IO.Compression.ZipFile]::Open($zip, 'Create')
Get-ChildItem $m -Recurse -File | ForEach-Object {
  $rel = $_.FullName.Substring($m.Length + 1).Replace('\','/')
  [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z, $_.FullName, $rel) | Out-Null
}
$z.Dispose()
Get-Item $zip | Select Name,Length
