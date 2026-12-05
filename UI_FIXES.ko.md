# BlueFox NX1 GSI UI 수정 (Magisk 모듈)

[English](UI_FIXES.md) | **한국어**

> GSI 설치가 아직이라면 [설치 가이드](INSTALL.ko.md)부터 진행하세요.

NX1(MT6768 / Helio G85, 540×1168, 밀도 269)에 Android 17 TrebleDroid 계열 GSI를 올리면 화면 쪽에 몇 가지 문제가 생깁니다.
이 문서는 그 문제들을 Magisk 모듈로 고치는 방법입니다. Evolution X에서 테스트했습니다.

정적 RRO 3개를 `/system/product/overlay`에 마운트하고 부팅 스크립트로 설정 몇 가지를 적용하는 구조라, 재부팅해도 그대로 유지됩니다.

| 항목 | 문제 | 수정 |
|---|---|---|
| 펀치홀 | NX1 펀치홀 정보 없음, 상태바 아이콘 가림 | 알약형 `config_mainBuiltInDisplayCutout` 지정 (framework-res 오버레이) |
| 상태바 | 시계가 둥근 모서리에 붙음 | `statusbar_extra_padding_start = 14` |
| 알림창 헤더 | 상태바보다 높음, 아이콘 정렬 어긋남 | 헤더 높이 56dp로 통일 (SystemUI 오버레이) |
| 빠른 설정 | 펼쳤을 때 큰 시계가 펀치홀에 가림 | 시계 위치를 펀치홀 아래로, 좌우 여백 25dp |
| 잠금화면 | 자물쇠 아이콘 작음 | `lock_icon_padding` 조정 |
| Pixel Launcher | At a Glance 글자 작음 | 글자·아이콘 확대 (런처 오버레이) |
| 런처 그리드 | "보통" 그리드가 항상 4×6<br>아이콘 81px, 앱 이름 15px | 런처 APK를 4×5로 패치 (별도 모듈)<br>아이콘 99px, 앱 이름 22px |
| Private Compute Services | "계속 중지됨" 팝업 반복 | `AstreaGrpcService`만 비활성화<br>(원인: MT6768에 AVF 없음) |
| surfaceflinger | 초당 약 137줄 로그 출력<br>CPU 코어 하나의 25~50% 소모 | `log.tag.surfaceflinger=S` |

화면 밀도는 순정값 **269** 그대로 두고, 밀도나 글꼴 크기는 바꾸지 않았습니다.

---

## 1. 준비

- **부트로더 언락**과 GSI 설치가 끝나 있어야 합니다 ([설치 가이드](INSTALL.ko.md)).
  - 모두 루트와 GSI를 전제로 한 수정이라, 잠긴 순정 상태에서는 쓸 수 없습니다.
    서명 없는 RRO는 거부되고, `/system`은 검증을 거치며, Magisk도 패치된 `init_boot`가 있어야 돌아갑니다.
  - Pixel Weather(5.6)만은 예외일 수도 있습니다. 순정이 `com.google.android.feature.PIXEL_EXPERIENCE`를 선언하고 있다면 가능하겠지만 확인해 보지는 않았습니다.
- PC: Windows, platform-tools(`adb`, `fastboot`), Python 3, `pip install pycryptodome`
  - APK는 순수 Python 빌더(`build_rro.py`)로 만들기 때문에 WSL, Android SDK, aapt2는 필요 없습니다.
- 순정 `init_boot_a` 백업 (Magisk 패치와 복구에 필요)

### Windows에서 기기가 안 잡힐 때
- **장치 관리자에는 보이는데 adb가 못 잡는 경우**에는 libusb 백엔드로 바꾸면 됩니다.
  ```powershell
  $env:ADB_LIBUSB='1'; adb kill-server; adb start-server
  ```
- **부트로더(VID_0E8D&PID_201C)에서 fastboot가 못 잡는 경우**는 libusb/WinUSB 드라이버가 잡혀 있을 때 생깁니다.
  관리자 PowerShell에서 해당 장치 `Device Parameters` 키의 `DeviceInterfaceGUIDs`를 `{F72FE0D4-CBCB-407D-8814-9ED673D0DD6B}`로 바꾸고 케이블을 다시 꽂으세요.
- **adb가 자꾸 끊기면** 전원 옵션에서 USB 선택적 절전 모드를 끄면 됩니다.

## 2. Magisk 루팅 (v31.1)

이 GSI는 `system`을 쓰기 가능으로 다시 마운트할 수 없습니다(`shared_blocks` ext4, `remount` 미지원).
그래서 오버레이는 Magisk의 시스템리스 마운트로 넣습니다.

1. `Magisk-v31.1.apk`를 설치합니다 (GitHub topjohnwu/Magisk 릴리스).
2. Magisk 앱에서 **순정 `init_boot_a`** 이미지를 패치(*설치 → 파일 선택 및 패치*)하고 결과물을 PC로 옮깁니다.
3. 플래시하고 재부팅합니다.
   ```powershell
   adb reboot bootloader
   fastboot flash init_boot_a magisk_patched-XXXX.img
   fastboot reboot
   ```
4. Magisk 앱을 한 번 실행해서 추가 설정과 재부팅을 마칩니다.
5. Magisk에서 **Shell**에 슈퍼유저 권한을 줍니다. 아래 `su` 명령에 필요하고, 이 GSI의 `su` 경로는 `/debug_ramdisk/su`입니다.

## 3. 빌드

```powershell
powershell -ExecutionPolicy Bypass -File .\build_all.ps1          # PATH의 python 사용
```
`NX1FrameworkOverlay.apk`, `NX1SystemUIOverlay.apk`, `NX1LauncherOverlay.apk`와 설치용 **`nx1_ui_overlays.zip`**이 만들어집니다.

처음 실행할 때 서명 키 `rro_key.pem`이 생성되는데, 사전 설치 오버레이는 플랫폼 서명이 필요 없어서 어떤 키를 써도 상관없습니다.
서명 키, APK, zip은 `.gitignore`에 들어 있어서 저장소에 올라가지 않습니다.

## 4. 설치

```powershell
adb push nx1_ui_overlays.zip /data/local/tmp/
adb shell "/debug_ramdisk/su -c 'magisk --install-module /data/local/tmp/nx1_ui_overlays.zip'"
adb reboot
```
Magisk 앱의 모듈 → 저장소에서 설치로 zip을 골라도 됩니다.

### 적용 확인
```powershell
adb shell "cmd overlay list | grep nx1"                       # 세 개 모두 [x]
adb shell settings get system statusbar_extra_padding_start   # 14
adb shell wm density                                          # 269
adb shell getprop log.tag.surfaceflinger                      # S
```

### 제거
Magisk 앱 → 모듈에서 *NX1 UI overlays*를 삭제하고 재부팅하면 됩니다.
부팅 스크립트가 바꾼 설정은 아래 명령으로 되돌립니다.
```sh
settings delete system statusbar_extra_padding_start
pm enable com.google.android.as.oss/com.google.android.apps.miphone.astrea.grpc.AstreaGrpcService
```

---

## 5. 수정 항목별 설명

### 5.1 펀치홀 (`NX1FrameworkOverlay`, 대상 `android`)
```
config_mainBuiltInDisplayCutout =
  M -80,18 L 80,18 A 38,38 0 0 1 80,94 L -80,94 A 38,38 0 0 1 -80,18 Z
```
화면 사진으로 직접 잰 값입니다. 540×1168 화면에서 알약 폭은 약 231px, 세로 위치는 19~94px입니다.
좌표는 화면 상단 가운데를 기준으로 한 픽셀 단위이고, 가로 ±118px(직선 ±80 + 반지름 38), 세로 18~94 범위입니다.

상태바 높이는 컷아웃 아래쪽에 맞춰집니다. 94px는 밀도 269에서 56dp라서, 시계와 아이콘이 펀치홀 양옆에 같은 높이로 놓입니다.
GSI가 기본으로 켜 두는 가상 컷아웃(`cutout.emulation.hole`)은 충돌하지 않도록 부팅 스크립트에서 끕니다.

### 5.2 SystemUI (`NX1SystemUIOverlay`, 대상 `com.android.systemui`)
| 리소스 | 값 | 효과 |
|---|---|---|
| `qs_header_height`<br>`qs_header_row_min_height`<br>`shade_header_system_icons_height`<br>`large_screen_shade_header_min_height` | 56dp | 알림창 헤더 높이를 상태바(94px)와 통일 |
| `qqs_layout_margin_top` | 44dp | 간이 빠른 설정 시작 위치를 헤더 바로 아래로 |
| `qs_panel_padding_top` | 108dp | 펼친 빠른 설정의 큰 시계 위치를 펀치홀 **아래**로 (세로 110~165px) |
| `qs_panel_padding` | 25dp | 알림창 헤더 좌우 여백 (시계 x ≈ 42px) |
| `lock_icon_padding` | 30px | 잠금화면 자물쇠 아이콘 크기 |

`statusbar_extra_padding_top`은 쓰면 상태바 시계가 작아지기 때문에, 부팅 스크립트에서 아예 지웁니다.

### 5.3 Pixel Launcher (`NX1LauncherOverlay`, 대상 `com.google.android.apps.nexuslauncher`)
| 리소스 | 기본값 | 변경값 |
|---|---|---|
| `enhanced_smartspace_text_size_title` | 18sp | 30sp |
| `enhanced_smartspace_text_size_small` | 14sp | 22sp |
| `enhanced_smartspace_icon_size` | 20dp | 32dp |

화면이 321×695dp로 작다 보니 런처가 홈 화면(At a Glance 포함)을 72% 정도로 줄여서 그립니다. 그만큼 값을 키워 잡았습니다.

### 5.4 Pixel Launcher 4×5 그리드 (별도 모듈 `nx1_launcher_grid`)
**4×6으로 고정되는 이유**

런처(`GridOption$Companion`)는 `res/xml/spec_row_count_4_col.xml`의 `<GridSize>` 중에서 `minDeviceWidthPx`/`minDeviceHeightPx` 조건을 만족하는 항목을 고르고, 그중 열이 가장 많은 것, 다음으로 행이 가장 많은 것을 씁니다.
그런데 이 빌드는 4×4, 4×5, 4×6 모두 조건값이 `0`이라 어떤 기기든 4×6이 선택됩니다.
이 화면에서 6행이면 칸 높이가 104px밖에 안 나와서 아이콘이 81px까지 줄어듭니다.

**해결 방법**

`patch_launcher_grid.py`로 런처 APK 안의 4×6 항목 `minDeviceHeightPx`를 999999로 바꿔서 4×6이 선택되지 않게 합니다.
RRO로 런처 XML을 덮어쓰는 방법은 `Invalid CellSpec found`로 런처가 죽어서 쓸 수 없습니다.

패치 후에는 기존 서명을 지우고, stored 항목을 정렬(zipalign)한 다음 APK Signature Scheme v2로 다시 서명합니다.
모듈이 **원래 경로**(`/system/system_ext/priv-app/NexusLauncherRelease/`)에 덮어쓰기 때문에 기본 홈 앱과 QuickStep 제공자 지위도 그대로 유지됩니다.

```powershell
adb pull /system/system_ext/priv-app/NexusLauncherRelease/NexusLauncherRelease.apk nl.apk
python patch_launcher_grid.py nl.apk NexusLauncherRelease.apk 5
powershell -ExecutionPolicy Bypass -File .\make_launcher_module.ps1     # -> nx1_launcher_grid.zip
adb push nx1_launcher_grid.zip /data/local/tmp/
adb shell "/debug_ramdisk/su -c 'magisk --install-module /data/local/tmp/nx1_launcher_grid.zip'"
adb reboot
```
재부팅 후 새 서명으로도 패키지가 정상 인식됐고(데이터 유지), `TouchInteractionService`(QuickStep)와 At a Glance 모두 문제없이 동작했습니다.
결과는 `inv.numRows: 5`, 칸 131px, 아이콘 99px, 앱 이름 22px입니다.

패치한 APK는 Google 바이너리라 **배포하면 안 됩니다.** 각자 기기에서 뽑아서 빌드하세요.
되돌리려면 *NX1 Pixel Launcher 4x5 grid* 모듈을 지우고 재부팅하면 됩니다.

### 5.5 부팅 스크립트 (`service.sh`)
```sh
setprop log.tag.surfaceflinger S
until [ "$(getprop sys.boot_completed)" = 1 ]; do sleep 2; done
settings put system statusbar_extra_padding_start 14
settings delete system statusbar_extra_padding_top
cmd overlay disable com.android.internal.display.cutout.emulation.hole
pm disable com.google.android.as.oss/com.google.android.apps.miphone.astrea.grpc.AstreaGrpcService
```

**Private Compute Services** (`com.google.android.as.oss`)

`AstreaGrpcService`가 `NoClassDefFoundError: android.system.virtualmachine.VirtualMachineDescriptor`로 계속 죽습니다. MT6768에 AVF/pKVM이 없어서 생기는 문제입니다.
이 서비스 하나만 끄고 나머지 기능은 그대로 둡니다.

**surfaceflinger 로그**

Android 17의 surfaceflinger와 vendor Mali GLES 드라이버가 버퍼 메타데이터를 요청하는데, Android 15 기준인 vendor gralloc mapper(`/vendor/lib64/hw/mapper.mediatek.so`)는 이를 지원하지 않습니다.
호출 위치는 `libGLES_mali.so`, `ScreenCaptureOutput::generateLuts`, `Layer::gatherBufferInfo`입니다.

그 결과 mapper가 `UNSUPPORTED`를 돌려주면서 `Failed to get metadata. Mapper error: 7`을 초당 137번 정도 찍습니다.
실측해 보면 로그가 켜져 있을 때 surfaceflinger가 코어 하나의 58~87%를 쓰고, 끄면 33% 정도로 내려갑니다.

호출 자체는 GSI나 vendor를 다시 빌드하지 않는 한 막을 수 없어서, 로그 태그만 꺼서 출력 비용을 없앴습니다.
다른 surfaceflinger 로그도 같이 안 보이게 되니, 디버깅할 때는 `setprop log.tag.surfaceflinger ""`로 되돌리면 됩니다.

### 5.6 Pixel Weather (`com.google.android.apps.weather`)
GSI에는 앱은 없고 `default-permissions_pixelweather.xml`만 들어 있습니다.
초기 설정 때 Play에서 설치됐다가 나중에 사라지는 경우가 있는데, 그 뒤로는 Play가 "기기와 호환되지 않음"이라며 재설치를 막습니다.
Play가 기기 모델로 걸러내서 그런 것이고, GSI가 `com.google.android.feature.PIXEL_EXPERIENCE`를 선언하고 있어서 앱 자체는 잘 돌아갑니다.

설치 방법입니다.
1. APKMirror에서 arm64 번들(`.apkm`)을 받습니다: *Pixel Weather → (arm64-v8a) (Android 15+) → Download APK Bundle*
2. 설치 전에 서명을 확인합니다. 안에 든 APK가 모두 APKMirror에 표시된 인증서와 같아야 합니다.
   (테스트한 1.1.20261012.1003342600 버전: SHA-256 `7751c458da05ba9100ad73926e3e50aae3ca63183c6aaeb21d225883439f8aa1`)
   ```powershell
   python apkcert.py pixel_weather.apkm
   ```
3. 설치 출처를 Play로 지정해서 분할 APK를 설치합니다.
   ```powershell
   Expand-Archive pixel_weather.apkm wx
   adb install-multiple -r -i com.android.vending (Get-ChildItem wx -Filter *.apk).FullName
   ```

일반 사용자 앱으로 설치되기 때문에 재부팅해도 남아 있습니다.
다만 Play가 호환되지 않는다고 보는 동안은 자동 업데이트가 안 될 가능성이 높으니, 새 버전은 같은 방법으로 다시 설치하면 됩니다.

### 5.7 배터리
18시간 동안(화면 켜짐 1시간 48분) 측정한 결과입니다.

| 항목 | 값 |
|---|---|
| 총 사용량 | 3178mAh 중 922mAh |
| 화면 켜짐 | 약 350mAh/h |
| 화면 꺼짐 | 약 17.5mAh/h (시간당 0.55%) |
| deep Doze 비율 | 화면 꺼진 시간의 83% |
| 온도 | CPU 45°C, 배터리 33°C |
| 크래시 | 없음 |

`dumpsys batterystats --charged`로 찾은 소모 요인입니다.

| 원인 | 내용 | 조치 |
|---|---|---|
| SystemUI `AudioIn` wakelock | EvoX "Now Playing"(`HybridMusicEngine`)<br>화면 꺼짐 상태에서도 마이크로 6초씩 녹음 | `adb shell settings put system now_playing_enabled 0`<br>(EvoX 설정에서 다시 켜기 가능) |
| `com.android.devicelockcontroller` | 할부 기기 확인 작업<br>10분 제한까지 실행<br>18시간 중 약 20분, 영향 작음 | `cmd appops set com.android.devicelockcontroller RUN_ANY_IN_BACKGROUND ignore`<br>보호된 패키지라 `pm disable-user`·컴포넌트 비활성화 불가<br>대기 제외 앱이라 효과 불확실 |
| `wlan0` 깨우기 | 화면 꺼짐 시 분당 약 3회<br>APF 정상(`mcast: DROP`), VPN 없음<br>남은 건 유니캐스트 트래픽 | 조치 없음 |

부하 평균이 항상 16 안팎으로 나오는데, 배터리와는 관계없습니다.
MediaTek Wi-Fi 커널 스레드(`hif_thread`, `main_thread`)가 대기 상태로 집계돼서 그렇게 보일 뿐이고, 실제 CPU는 78% 정도 놀고 있습니다.

appops 설정은 재부팅하면 초기화되니, 유지하려면 Magisk 부팅 스크립트로 넣어 두세요.
```sh
# root로 실행 (adb shell /debug_ramdisk/su), 줄바꿈은 LF
mkdir -p /data/adb/service.d
printf '#!/system/bin/sh\nuntil [ "$(getprop sys.boot_completed)" = 1 ]; do sleep 5; done\nsleep 20\ncmd appops set com.android.devicelockcontroller RUN_ANY_IN_BACKGROUND ignore\n' > /data/adb/service.d/nx1_devicelock.sh
chmod 755 /data/adb/service.d/nx1_devicelock.sh
```

### 5.8 루팅 숨김과 Play Integrity
은행 앱처럼 루팅 여부를 직접 검사하는 앱은 아래처럼 대응합니다.
```sh
# root로 실행
magisk --sqlite "REPLACE INTO settings (key,value) VALUES('zygisk',1)"
magisk --sqlite "REPLACE INTO settings (key,value) VALUES('denylist',1)"
magisk --sqlite "REPLACE INTO denylist (package_name,process) VALUES('com.google.android.gms','com.google.android.gms')"
magisk --sqlite "REPLACE INTO denylist (package_name,process) VALUES('com.google.android.gms','com.google.android.gms.unstable')"
magisk --sqlite "REPLACE INTO denylist (package_name,process) VALUES('com.android.vending','com.android.vending')"
mkdir -p /data/adb/post-fs-data.d
printf '#!/system/bin/sh\nresetprop -n ro.debuggable 0\n' > /data/adb/post-fs-data.d/nx1_integrity.sh
chmod 755 /data/adb/post-fs-data.d/nx1_integrity.sh
```
적용 후 재부팅하고, 루팅 때문에 실행되지 않는 앱이 있으면 같은 방식으로 DenyList에 추가하면 됩니다.
참고로 이 GSI는 `user` 빌드인데도 `ro.debuggable=1`로 나와서 위 스크립트로 바꿔 줍니다. `verifiedbootstate=green`, `flash.locked=1`은 원래부터 순정값으로 나옵니다.

**Play Integrity 결과**

| 등급 | 결과 | 비고 |
|---|---|---|
| BASIC | 통과 | 롬 내장 Play Integrity 기능(EvoX 설정) 사용 시<br>미사용 시 전부 *UNEVALUATED* (`deviceAttributes: {}`) |
| DEVICE | 실패 | TEE에 증명 키 없음 |
| STRONG | 실패 | TEE에 증명 키 없음 |

Magisk 모듈로는 어느 등급도 해결되지 않습니다.

DEVICE·STRONG이 안 되는 건 TEE에 증명 키가 없기 때문입니다.
TrustKernel KeyMint3가 키 증명을 할 때마다 `ensure_keybox failed`(`ATTESTATION_KEYS_NOT_PROVISIONED`, -74)를 찍습니다.

이 기기는 원격 키 프로비저닝(RKP)을 쓰는데, GSI에서는 꺼져 있고 서버 주소도 비어 있습니다.
아래 명령으로 켜면 Google 서버까지는 연결되지만, TEE가 `Device not authorized to make request TA call`(`vendor.trustkernel.rkp.uploaded=false`)로 CSR 생성을 거부합니다.
```sh
device_config put remote_key_provisioning_native enable_rkpd true
resetprop remote_provisioning.hostname remoteprovisioning.googleapis.com
```

PlayIntegrityFork v19(Pixel canary fingerprint, first API 32, `spoofProvider`, `spoofVendingSdk`까지 시도)와 TrickyStore 1.4.1 + AOSP 기본 소프트웨어 keybox 조합도 효과가 없었습니다.
남은 방법은 유출된 keybox를 쓰는 것뿐인데, 여기서는 다루지 않습니다.

결과적으로 DEVICE·STRONG 무결성을 요구하는 앱은 실행되지 않습니다. 예를 들어 Claude 앱은 Play에서 설치했는데도 "Play에서 설치되지 않음"으로 나옵니다.
TEE 키가 언락할 때 지워진 건지 원래부터 없던 건지는 확인하지 못했습니다. 순정 TEE 관련 파티션 백업이 있어야 판단할 수 있습니다.

---

## 6. 오버레이 구조 (다른 기기에 응용할 때)

**오버레이를 일반 앱으로 설치하지 않는 이유**

SystemUI와 framework는 `<overlayable>`을 선언하지 않기 때문에, `/data`에 설치한 RRO는 플랫폼 서명이 없으면 거부됩니다.
반면 `/product/overlay`에 **사전 설치된** 오버레이는 서명과 상관없이 신뢰되므로, Magisk로 그 경로에 마운트하는 방식을 씁니다.

**`isStatic="true"`를 쓰는 이유**

정적 사전 설치 오버레이는 부팅할 때마다 자동으로 켜지고, 실수로 꺼질 일도 없습니다.
이 속성이 없으면 재부팅 후 꺼진 상태로 올라옵니다.

**`cmd overlay fabricate`를 쓰지 않는 이유**

fabricated 오버레이는 데이터 타입 16~31만 지원해서 dimension 값을 넣을 수 없고, 재부팅하면 사라집니다.

**도구**

`build_rro.py`는 아래 구성의 최소 APK를 직접 만듭니다.
- 바이너리 `AndroidManifest.xml` (`<overlay targetPackage=… priority=10 isStatic=true>`)
- `dimen`/`string` 항목을 담은 `resources.arsc` (stored, 4바이트 정렬)
- APK Signature Scheme v2 블록

사용법은 `python build_rro.py out.apk <대상 패키지> <오버레이 패키지> dimen/NAME=12dp string/NAME=text ...`입니다.

리소스 이름을 찾을 때는 아래 스크립트를 쓰면 됩니다.
- `python dimens.py <app.apk> <정규식>`: APK의 dimen 목록
- `python axml_dump.py <app.apk> res/layout/x.xml`: 컴파일된 XML을 리소스 이름까지 풀어서 출력

### 한계
- **런처 XML은 오버레이할 수 없습니다.**
  Pixel Launcher XML(예: `spec_handheld_workspace_cell_4_col.xml`)을 RRO로 바꾸면 `Invalid CellSpec found`로 런처가 죽습니다. 오버레이 XML 안의 커스텀 속성 ID가 해석되지 않아서 값이 전부 0으로 읽히기 때문입니다.
  아이콘 크기는 칸 높이에 묶여 있으니, 행 수를 줄이는 게 실제 해결책입니다 (5.4).
- 화면 밀도를 올려도 런처에는 소용이 없습니다. 행은 6개 그대로고 아이콘만 더 작아집니다 (300으로 테스트).
- 통화/VoLTE/IMS는 이 모듈에서 다루지 않습니다. [설치 가이드 8장](INSTALL.ko.md#8-lg-u-volte-참고-미적용)을 참고하세요.

## 7. adb 팁
- `adb root` 상태에서는 adbd가 `u:r:su:s0`로 돌기 때문에 SELinux가 fd 사용을 막아서 `cmd`/`settings`/`pm`이 *Failed transaction*으로 실패합니다.
  `adb unroot` 하고, root가 필요한 명령은 `/debug_ramdisk/su -c`로 실행하세요.
- PowerShell은 `adb shell "..."` 안의 `$(...)`, `[`, `{`를 망가뜨립니다.
  명령을 `.sh` 파일로 만들어 push한 다음 실행하는 게 편하고, CRLF는 `sed -i 's/\r$//'`로 먼저 지워 주세요.
