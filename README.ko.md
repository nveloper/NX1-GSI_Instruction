# BlueFox NX1 GSI UI 수정 (Magisk 모듈)

[English](README.md) | **한국어**

> GSI 설치부터 해야 하면: [설치 가이드](INSTALL.ko.md)

**BlueFox NX1**(MT6768 / Helio G85, 540×1168, 밀도 269)에 Android 17 TrebleDroid 계열 GSI(EvoX로 테스트)를 올렸을 때 거슬리는 부분 수정 모음.
재부팅해도 유지되고, 그대로 따라 하면 똑같이 재현됨.
**Magisk 모듈 하나**로 정적 RRO 3개를 `/system/product/overlay`에 넣고 부팅 스크립트 하나를 돌리는 구조.

| 항목 | GSI 기본 상태 | 수정 내용 |
|---|---|---|
| 펀치홀 | NX1 펀치홀 정보가 없어서 상태바 아이콘이 가려짐 | framework-res 오버레이로 알약 모양 `config_mainBuiltInDisplayCutout` 지정 |
| 상태바 | 시계가 둥근 모서리에 붙음 | `statusbar_extra_padding_start = 14` |
| 알림창 헤더 | 일반 상태바보다 높고 아이콘 정렬이 어긋남 | SystemUI 오버레이로 헤더 높이 56dp 통일 |
| 빠른 설정 펼침 | 큰 시계가 펀치홀 뒤에 숨음 | SystemUI 오버레이로 시계를 펀치홀 아래로 내림, 좌우 여백 25dp |
| 잠금화면 | 자물쇠 아이콘이 작음 | SystemUI 오버레이 `lock_icon_padding` |
| Pixel Launcher | At a Glance가 너무 작음 | 런처 오버레이로 글자·아이콘 확대 |
| Pixel Launcher 그리드 | "보통" 그리드가 항상 4×6 → 아이콘 81px, 앱 이름 15px로 쪼그라듦 | 별도 모듈: 런처 APK를 4×5로 패치 (아이콘 99px, 앱 이름 22px) |
| Private Compute Services | "계속 중지됨" 반복 | `AstreaGrpcService`만 비활성화 (MT6768엔 AVF가 없어서 생기는 오류) |
| surfaceflinger | 로그가 초당 137줄 정도 쌓이면서 CPU 코어 하나의 25~50%를 로그 찍는 데 씀 | `log.tag.surfaceflinger=S` |

> 화면 밀도는 순정 그대로 **269**. 밀도나 글꼴 크기는 건드리지 않음.

---

## 1. 준비

- **부트로더 언락** + GSI 설치·부팅까지 끝난 상태 ([설치 가이드](INSTALL.ko.md))
  - 여기 있는 건 전부 루트와 GSI가 전제. 잠긴 순정 NX1에는 오버레이, 런처 패치, 부팅 스크립트 어느 것도 적용 불가
    (권한 없는 RRO는 거부되고, `/system`은 검증되고, Magisk는 패치된 `init_boot`가 있어야 함)
  - Pixel Weather(5.6)만 예외 가능성 있음. 순정이 `com.google.android.feature.PIXEL_EXPERIENCE`를 선언한다면 될 수도 있는데, 테스트 안 해 봄
  - 언락하면 데이터 초기화됨
- PC: Windows + platform-tools(`adb`, `fastboot`) + Python 3, `pip install pycryptodome`
  - WSL, Android SDK, aapt2 필요 없음. APK는 순수 Python 빌더(`build_rro.py`)로 만듦
- 순정 `init_boot_a` 백업 (Magisk 패치용, 복구용)

### Windows USB 문제 (겪을 때만)
- **장치 관리자엔 보이는데 adb가 못 잡을 때** → libusb 백엔드로 전환
  ```powershell
  $env:ADB_LIBUSB='1'; adb kill-server; adb start-server
  ```
- **부트로더(VID_0E8D&PID_201C)에서 fastboot가 못 잡을 때** (libusb/WinUSB 드라이버가 잡혀 있는 경우)
  - 관리자 PowerShell에서 해당 장치의 `Device Parameters` 레지스트리 키에 있는 `DeviceInterfaceGUIDs`를 `{F72FE0D4-CBCB-407D-8814-9ED673D0DD6B}`로 바꾸고 케이블 다시 꽂기
- **adb가 자꾸 끊길 때** → USB 선택적 절전 끄기 (`powercfg`, 전원 옵션 → USB 설정)

## 2. Magisk 루팅 (v31.1)

이 GSI는 `system`을 읽기/쓰기로 다시 마운트할 수 없음(`shared_blocks` ext4, `remount` 없음). 그래서 Magisk의 시스템리스 마운트로 오버레이를 넣음.

1. `Magisk-v31.1.apk` 설치 (GitHub topjohnwu/Magisk 릴리스)
2. Magisk 앱에서 **순정 `init_boot_a`** 이미지 패치 (*설치 → 파일 선택 및 패치*) 후 결과물을 PC로 가져오기
3. 플래시하고 재부팅
   ```powershell
   adb reboot bootloader
   fastboot flash init_boot_a magisk_patched-XXXX.img
   fastboot reboot
   ```
4. Magisk 한 번 실행해서 추가 설정 재부팅까지 진행
5. Magisk에서 **Shell**에 슈퍼유저 허용 (아래 `su` 명령에 필요). 이 GSI에선 `su` 경로가 `/debug_ramdisk/su`

## 3. 빌드

```powershell
powershell -ExecutionPolicy Bypass -File .\build_all.ps1          # PATH에 있는 python 사용
```
- 결과물: `NX1FrameworkOverlay.apk`, `NX1SystemUIOverlay.apk`, `NX1LauncherOverlay.apk`, **`nx1_ui_overlays.zip`**
- 처음 실행하면 서명 키 `rro_key.pem`이 만들어짐. 아무 키나 상관없음 (사전 설치 오버레이는 플랫폼 서명이 필요 없음)
- 서명 키, APK, zip은 저장소에 올라가지 않게 `.gitignore`에 들어 있음

## 4. 설치

```powershell
adb push nx1_ui_overlays.zip /data/local/tmp/
adb shell "/debug_ramdisk/su -c 'magisk --install-module /data/local/tmp/nx1_ui_overlays.zip'"
adb reboot
```
Magisk 앱 → 모듈 → 저장소에서 설치로 zip을 골라도 됨.

### 부팅 후 확인
```powershell
adb shell "cmd overlay list | grep nx1"                       # 세 개 모두 [x] 여야 함
adb shell settings get system statusbar_extra_padding_start   # 14
adb shell wm density                                          # 269
adb shell getprop log.tag.surfaceflinger                      # S
```

### 제거
- Magisk 앱 → 모듈 → *NX1 UI overlays* 삭제 → 재부팅
- 부팅 스크립트가 바꾼 설정 되돌리기:
  - `settings delete system statusbar_extra_padding_start`
  - `pm enable com.google.android.as.oss/com.google.android.apps.miphone.astrea.grpc.AstreaGrpcService`

---

## 5. 무엇을 왜 바꿨나

### 5.1 펀치홀 (`NX1FrameworkOverlay`, 대상 `android`)
```
config_mainBuiltInDisplayCutout =
  M -80,18 L 80,18 A 38,38 0 0 1 80,94 L -80,94 A 38,38 0 0 1 -80,18 Z
```
- 화면 사진으로 실측: 540×1168 화면에서 알약 폭 약 231px, 세로 19~94px
- 경로는 화면 위쪽 가운데 기준 픽셀 좌표. 전체 폭 ±118px(직선 구간 ±80 + 반지름 38), 세로 18~94
- 상태바 높이가 컷아웃 아래쪽에 맞춰짐 → 94px = 밀도 269에서 56dp. 그래서 시계와 아이콘이 펀치홀 옆, 같은 높이에 자리 잡음
- GSI가 기본으로 켜 두는 가상 컷아웃(`cutout.emulation.hole`)은 충돌하지 않게 부팅 스크립트에서 끔

### 5.2 SystemUI (`NX1SystemUIOverlay`, 대상 `com.android.systemui`)
| 리소스 | 값 | 효과 |
|---|---|---|
| `qs_header_height`, `qs_header_row_min_height`, `shade_header_system_icons_height`, `large_screen_shade_header_min_height` | 56dp | 알림창 내렸을 때 헤더 높이를 일반 상태바(94px)와 맞춤 |
| `qqs_layout_margin_top` | 44dp | 간이 빠른 설정이 헤더 아래에서 시작 |
| `qs_panel_padding_top` | 108dp | 빠른 설정 펼쳤을 때 큰 시계가 펀치홀 **아래**로 옴 (세로 110~165px) |
| `qs_panel_padding` | 25dp | 알림창 헤더 좌우 여백 (시계 x ≈ 42px) |
| `lock_icon_padding` | 30px | 잠금화면 자물쇠 아이콘 |

`statusbar_extra_padding_top`은 **쓰지 말 것.** 상태바 시계가 작아짐. 부팅 스크립트에서 지움.

### 5.3 Pixel Launcher (`NX1LauncherOverlay`, 대상 `com.google.android.apps.nexuslauncher`)
| 리소스 | 기본값 | 변경값 |
|---|---|---|
| `enhanced_smartspace_text_size_title` | 18sp | 30sp |
| `enhanced_smartspace_text_size_small` | 14sp | 22sp |
| `enhanced_smartspace_icon_size` | 20dp | 32dp |

화면이 321×695dp로 작아서 런처가 홈 화면(At a Glance 포함)을 72% 정도로 줄여 그림. 그래서 값을 크게 잡음.

### 5.4 Pixel Launcher 4×5 그리드 (별도 모듈 `nx1_launcher_grid`)
**4×6으로 고정되는 이유**
- 런처(`GridOption$Companion`)는 `res/xml/spec_row_count_4_col.xml`의 `<GridSize>` 중 `minDeviceWidthPx`/`minDeviceHeightPx` 조건을 통과한 것 가운데 열이 가장 많은 것, 그다음 행이 가장 많은 것을 고름
- 이 빌드는 4×4, 4×5, 4×6 세 항목 모두 조건값이 `0` → 어떤 폰이든 4×6이 뽑힘
- 6행이면 이 화면에서 칸 높이가 104px밖에 안 돼서 아이콘이 81px로 줄어듦

**해결 방법**
- `patch_launcher_grid.py`가 런처 APK 안에서 4×6 항목의 `minDeviceHeightPx`를 999999로 바꿈
- RRO로는 안 됨. 런처 XML을 오버레이하면 `Invalid CellSpec found`로 런처가 죽음
- 기존 서명 제거 → stored 항목 정렬(zipalign) → APK Signature Scheme v2로 재서명
- 모듈이 **원래 경로**(`/system/system_ext/priv-app/NexusLauncherRelease/`)에 그대로 덮어써서 기본 홈 앱 + QuickStep 제공자 지위가 유지됨

```powershell
adb pull /system/system_ext/priv-app/NexusLauncherRelease/NexusLauncherRelease.apk nl.apk
python patch_launcher_grid.py nl.apk NexusLauncherRelease.apk 5
powershell -ExecutionPolicy Bypass -File .\make_launcher_module.ps1     # -> nx1_launcher_grid.zip
adb push nx1_launcher_grid.zip /data/local/tmp/
adb shell "/debug_ramdisk/su -c 'magisk --install-module /data/local/tmp/nx1_launcher_grid.zip'"
adb reboot
```
- 재부팅 후 확인한 결과: 새 서명으로 패키지 정상 인식(데이터 유지), `TouchInteractionService`(QuickStep) 동작, 크래시 없음, At a Glance 정상, `inv.numRows: 5`, 칸 131px, 아이콘 99px, 앱 이름 22px
- 패치된 APK는 Google 바이너리라 **배포 금지.** 각자 자기 기기에서 뽑아서 빌드할 것
- 되돌리기: *NX1 Pixel Launcher 4x5 grid* 모듈 삭제 후 재부팅

### 5.5 부팅 스크립트 (`service.sh`)
```sh
setprop log.tag.surfaceflinger S
until [ "$(getprop sys.boot_completed)" = 1 ]; do sleep 2; done
settings put system statusbar_extra_padding_start 14
settings delete system statusbar_extra_padding_top
cmd overlay disable com.android.internal.display.cutout.emulation.hole
pm disable com.google.android.as.oss/com.google.android.apps.miphone.astrea.grpc.AstreaGrpcService
```
- **Private Compute Services** (`com.google.android.as.oss`)
  - `AstreaGrpcService`가 `NoClassDefFoundError: android.system.virtualmachine.VirtualMachineDescriptor`로 죽음. MT6768에 AVF/pKVM이 없어서 생기는 문제
  - 이 서비스 하나만 끄고 나머지 기능은 그대로 둠
- **surfaceflinger 로그 폭주**
  - Android 17의 surfaceflinger와 vendor Mali GLES 드라이버가, Android 15 시절 vendor gralloc mapper(`/vendor/lib64/hw/mapper.mediatek.so`)가 모르는 버퍼 메타데이터를 요청함
    (호출 위치: `libGLES_mali.so`, `ScreenCaptureOutput::generateLuts`, `Layer::gatherBufferInfo`)
  - mapper는 `UNSUPPORTED`로 답하고 `Failed to get metadata. Mapper error: 7`을 초당 137번 정도 찍음
  - surfaceflinger CPU 사용량 실측: 로그 켜면 코어 하나의 58~87%, 끄면 약 33%
  - 호출 자체는 GSI나 vendor를 다시 빌드하지 않는 한 못 없앰. 로그 태그만 꺼서 로그 생성 비용을 없앤 것
  - 부작용: 다른 surfaceflinger 로그도 같이 안 보임. 디버깅할 땐 `setprop log.tag.surfaceflinger ""`

### 5.6 Pixel Weather (`com.google.android.apps.weather`)
- GSI에는 앱은 없고 `default-permissions_pixelweather.xml`만 들어 있음
- 초기 설정 때 Play로 깔렸다가 나중에 사라지는 경우가 있음. 그 뒤엔 Play가 "기기와 호환되지 않음"이라며 재설치를 막음
  - Play가 기기 모델로 걸러서 그런 것. GSI가 `com.google.android.feature.PIXEL_EXPERIENCE`를 선언하고 있어서 앱 자체는 잘 돌아감

설치 방법
1. APKMirror에서 arm64 번들(`.apkm`) 받기: *Pixel Weather → (arm64-v8a) (Android 15+) → Download APK Bundle*
2. 설치 전에 서명 확인. 안에 든 APK가 전부 APKMirror에 표시된 인증서와 같아야 함
   (테스트한 버전 1.1.20261012.1003342600: SHA-256 `7751c458da05ba9100ad73926e3e50aae3ca63183c6aaeb21d225883439f8aa1`)
   ```powershell
   python apkcert.py pixel_weather.apkm
   ```
3. 분할 APK 설치 (설치 출처를 Play로 기록)
   ```powershell
   Expand-Archive pixel_weather.apkm wx
   adb install-multiple -r -i com.android.vending (Get-ChildItem wx -Filter *.apk).FullName
   ```
- 일반 사용자 앱으로 설치돼서 재부팅해도 유지됨
- Play가 호환 안 된다고 보는 동안은 자동 업데이트가 안 될 가능성이 큼. 새 버전은 같은 방법으로 다시 설치

### 5.7 배터리 분석과 선택 설정
- 18시간 실측 (화면 켬 1시간 48분): 3178mAh 중 922mAh 사용
- 화면 켬 약 350mAh/h, 화면 끔 약 17.5mAh/h(시간당 0.55%). 화면 끈 시간의 83%를 deep Doze로 보냄
- CPU 45°C, 배터리 33°C, 크래시 없음

`dumpsys batterystats --charged`에서 찾은 줄일 수 있는 소모 세 가지:

| 원인 | 내용 | 조치 |
|---|---|---|
| SystemUI `AudioIn` wakelock | EvoX "Now Playing"(`HybridMusicEngine`)이 화면 꺼져 있어도 마이크로 6초씩 녹음함 | `adb shell settings put system now_playing_enabled 0` (EvoX 설정에서 다시 켤 수 있음) |
| `com.android.devicelockcontroller` | 할부 기기 확인 작업이 10분 제한까지 돌다 끝남 | 보호된 패키지라 `pm disable-user`나 컴포넌트 비활성화가 안 됨. `cmd appops set com.android.devicelockcontroller RUN_ANY_IN_BACKGROUND ignore`가 할 수 있는 최대치인데 효과는 불확실 (대기 제외 앱이라). 영향은 작음 (18시간 중 약 20분 깨어 있음) |
| `wlan0` 깨움 (화면 끔 상태 분당 3회 정도) | APF 정상 동작(`mcast: DROP`), VPN 없음. 남은 건 유니캐스트 트래픽 | 그대로 둠 |

- 부하 평균이 늘 16 정도로 보이는 건 MediaTek Wi-Fi 커널 스레드(`hif_thread`, `main_thread`)가 대기 상태로 집계돼서 그런 것. CPU는 78% 정도 놀고 있어서 배터리와는 무관

appops 설정은 **재부팅하면 초기화됨.** Magisk 부팅 스크립트로 고정:
```sh
# root로 실행 (adb shell /debug_ramdisk/su), 줄바꿈은 LF
mkdir -p /data/adb/service.d
printf '#!/system/bin/sh\nuntil [ "$(getprop sys.boot_completed)" = 1 ]; do sleep 5; done\nsleep 20\ncmd appops set com.android.devicelockcontroller RUN_ANY_IN_BACKGROUND ignore\n' > /data/adb/service.d/nx1_devicelock.sh
chmod 755 /data/adb/service.d/nx1_devicelock.sh
```

### 5.8 루팅 숨기기와 Play Integrity
자체적으로 루팅을 검사하는 앱(은행 앱 등)용 루팅 숨기기:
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
- 재부팅. 루팅 폰에서 안 켜지는 앱이 있으면 같은 방법으로 DenyList에 추가
- 이 GSI는 `user` 빌드인데도 `ro.debuggable=1`로 나옴. `verifiedbootstate=green`, `flash.locked=1`은 이미 순정값으로 보고함

**Play Integrity: BASIC은 롬 내장 기능으로만 통과, DEVICE·STRONG은 불가. 모듈로는 어느 것도 안 됨.**
- 롬의 Play Integrity 기능(EvoX 설정)을 켜면 BASIC 통과
- 이 기능을 안 켜면 전부 *UNEVALUATED* (`deviceAttributes: {}`)
- DEVICE·STRONG이 안 되는 이유는 TEE에 인증 키가 없어서:
  - TrustKernel KeyMint3가 인증할 때마다 `ensure_keybox failed`를 찍음 (`ATTESTATION_KEYS_NOT_PROVISIONED`, -74)
  - 이 기기는 원격 키 발급(RKP)을 쓰는데, GSI에선 꺼져 있고 서버 주소도 없음. 켜면
    (`device_config put remote_key_provisioning_native enable_rkpd true`, `resetprop remote_provisioning.hostname remoteprovisioning.googleapis.com`)
    Google까지는 연결되지만 TEE가 CSR 생성을 거부함: `Device not authorized to make request TA call` (`vendor.trustkernel.rkp.uploaded=false`)
  - 효과 없었던 것: PlayIntegrityFork v19 (Pixel canary fingerprint, first API 32, `spoofProvider`, `spoofVendingSdk` 모두 시도), TrickyStore 1.4.1 + 기본 AOSP 소프트웨어 keybox
  - 남은 방법은 유출된 keybox뿐인데 여기선 다루지 않음
- 결과: DEVICE·STRONG 무결성을 요구하는 앱은 안 돌아감. 예를 들어 Claude 앱은 설치 출처가 Play인데도 "Play에서 설치되지 않았다"고 뜸
- TEE 키가 언락할 때 지워진 건지 원래 없었던 건지는 모름. 순정 TEE 관련 파티션 백업이 있어야 판단 가능

---

## 6. 오버레이 동작 원리 (다른 기기에 응용할 때)

- **그냥 오버레이 앱으로 설치하면 안 되는 이유**: SystemUI와 framework는 `<overlayable>`을 선언하지 않음. 그래서 `/data`에 깐 RRO는 플랫폼 서명이 없으면 거부됨. `/product/overlay`에 **사전 설치된** 오버레이는 서명과 무관하게 신뢰됨 → Magisk가 거기에 시스템리스로 마운트
- **`isStatic="true"`를 쓰는 이유**: 정적 사전 설치 오버레이는 부팅할 때마다 자동으로 켜지고 실수로 꺼지지 않음. 이게 없으면 재부팅 후 꺼진 상태로 나옴
- **`cmd overlay fabricate`를 안 쓰는 이유**: fabricated 오버레이는 데이터 타입 16~31만 받아서 dimension을 못 넣고, 재부팅하면 사라짐
- `build_rro.py`는 최소한의 APK를 직접 만듦
  - 바이너리 `AndroidManifest.xml` (`<overlay targetPackage=… priority=10 isStatic=true>`)
  - `dimen`/`string` 항목이 든 `resources.arsc` (stored, 4바이트 정렬)
  - APK Signature Scheme v2 블록
  - 사용법: `python build_rro.py out.apk <대상 패키지> <오버레이 패키지> dimen/NAME=12dp string/NAME=text ...`
- 리소스 이름 찾기
  - `python dimens.py <app.apk> <정규식>`: APK의 dimen 목록
  - `python axml_dump.py <app.apk> res/layout/x.xml`: 컴파일된 XML을 리소스 이름까지 풀어서 출력

### 알려진 한계
- **런처 XML은 오버레이 불가.** Pixel Launcher XML(예: `spec_handheld_workspace_cell_4_col.xml`)을 RRO로 바꾸면 런처가 죽음 (`Invalid CellSpec found` — 오버레이 XML 안의 커스텀 속성 ID가 안 풀려서 값이 전부 0으로 읽힘). 아이콘 크기는 어차피 칸 높이에 묶여 있어서, 진짜 해결책은 행 수를 줄이는 것 (5.4)
- 화면 밀도를 올려도 런처엔 소용없음. 행은 6 그대로고 아이콘만 더 작아짐 (300으로 테스트)
- 통화/VoLTE/IMS는 통신사·vendor 영역이라 여기선 안 건드림. [설치 가이드 8번](INSTALL.ko.md#8-lg-u-통화-volte) 참고

## 7. adb로 기기 다룰 때 팁
- `adb root` 하면 adbd가 `u:r:su:s0`로 돌면서 `cmd`/`settings`/`pm`이 *Failed transaction*으로 실패함 (SELinux가 fd 사용을 막음). `adb unroot` 하고 root가 필요한 건 `/debug_ramdisk/su -c`로
- PowerShell은 `adb shell "..."` 안의 `$(...)`, `[`, `{`를 망가뜨림. `.sh` 파일로 만들어 push해서 실행할 것 (CRLF는 먼저 `sed -i 's/\r$//'`로 제거)
