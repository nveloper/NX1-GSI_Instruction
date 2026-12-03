# Packs the patched Pixel Launcher (Medium grid = 4x5) into its own Magisk module (nx1_launcher_grid.zip).
# Kept separate from nx1_ui_overlays so it can be removed alone if the launcher misbehaves.
# Input: NexusLauncherRelease.apk produced by patch_launcher_grid.py
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$m = Join-Path $here "module_launcher"
Remove-Item -Recurse -Force $m -ErrorAction SilentlyContinue
$d = Join-Path $m "system\system_ext\priv-app\NexusLauncherRelease"
New-Item -ItemType Directory -Force $d | Out-Null
Copy-Item (Join-Path $here "NexusLauncherRelease.apk") $d
$lf = { param($p,$t) [IO.File]::WriteAllText($p, ($t -replace "`r`n","`n")) }
& $lf (Join-Path $m "module.prop") @"
id=nx1_launcher_grid
name=NX1 Pixel Launcher 4x5 grid
version=v1
versionCode=1
author=nx1-gsi
description=Pixel Launcher with the Medium grid fixed to 4x5 (stock build always picks 4x6). Re-signed APK, same package/path, QuickStep intact.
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
$zip = Join-Path $here "nx1_launcher_grid.zip"
Remove-Item $zip -ErrorAction SilentlyContinue
Add-Type -AssemblyName System.IO.Compression.FileSystem
$z = [IO.Compression.ZipFile]::Open($zip, 'Create')
Get-ChildItem $m -Recurse -File | ForEach-Object {
  $rel = $_.FullName.Substring($m.Length + 1).Replace('\','/')
  [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z, $_.FullName, $rel) | Out-Null
}
$z.Dispose()
Get-Item $zip | Select Name,Length
