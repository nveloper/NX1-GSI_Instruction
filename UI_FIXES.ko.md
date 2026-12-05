# BlueFox NX1 GSI UI 수정 (Magisk 모듈)

[English](UI_FIXES.md) | **한국어**

> GSI 설치가 아직이라면 [설치 가이드](INSTALL.ko.md)부터 진행한다.

**BlueFox NX1**에 Android 17 TrebleDroid 계열 GSI를 올리면 생기는 UI 문제를 고치는 Magisk 모듈이다.

- 기기: MT6768 / Helio G85, 540×1168, 밀도 269
- 테스트 GSI: Evolution X
- 구성: 정적 RRO 3개를 `/system/product/overlay`에 마운트 + 부팅 스크립트
- 재부팅 후에도 유지된다.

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

> 화면 밀도는 순정값 **269**를 그대로 쓴다.
> 밀도와 글꼴 크기는 바꾸지 않는다.

---

## 1. 요구 사항

- **부트로더 언락**, GSI 설치·부팅 완료 ([설치 가이드](INSTALL.ko.md))
  - 모든 수정은 루트와 GSI를 전제로 한다.
  - 잠긴 순정 NX1에서는 오버레이, 런처 패치, 부팅 스크립트 모두 쓸 수 없다.
    - 서명 없는 RRO는 거부된다.
    - `/system`은 검증 대상이다.
    - Magisk는 패치된 `init_boot`가 있어야 동작한다.
  - Pixel Weather(5.6)는 예외일 수 있다.
    순정이 `com.google.android.feature.PIXEL_EXPERIENCE`를 선언한다면 가능하겠지만 확인하지 않았다.
  - 언락하면 데이터가 초기화된다.
- PC: Windows, platform-tools(`adb`, `fastboot`), Python 3, `pip install pycryptodome`
  - WSL, Android SDK, aapt2는 필요 없다.
  - APK는 순수 Python 빌더(`build_rro.py`)로 만든다.
- 순정 `init_boot_a` 백업 (Magisk 패치와 복구에 필요)

### Windows USB 인식 문제
- **장치 관리자에는 보이지만 adb가 인식하지 못할 때**: libusb 백엔드로 바꾼다.
  ```powershell
  $env:ADB_LIBUSB='1'; adb kill-server; adb start-server
  ```
- **부트로더(VID_0E8D&PID_201C)에서 fastboot가 인식하지 못할 때** (libusb/WinUSB 드라이버가 잡혀 있는 경우):
  관리자 PowerShell에서 해당 장치 `Device Parameters` 키의 `DeviceInterfaceGUIDs`를 `{F72FE0D4-CBCB-407D-8814-9ED673D0DD6B}`로 바꾸고 케이블을 다시 연결한다.
- **adb 연결이 자주 끊길 때**: 전원 옵션에서 USB 선택적 절전 모드를 끈다.

## 2. Magisk 루팅 (v31.1)

이 GSI는 `system`을 쓰기 가능으로 다시 마운트할 수 없다(`shared_blocks` ext4, `remount` 미지원).
그래서 오버레이는 Magisk 시스템리스 마운트로 넣는다.

1. `Magisk-v31.1.apk` 설치 (GitHub topjohnwu/Magisk 릴리스)
2. Magisk 앱에서 **순정 `init_boot_a`** 이미지를 패치(*설치 → 파일 선택 및 패치*)하고 결과물을 PC로 옮긴다.
3. 플래시 후 재부팅:
   ```powershell
   adb reboot bootloader
   fastboot flash init_boot_a magisk_patched-XXXX.img
   fastboot reboot
   ```
4. Magisk 앱을 한 번 실행해 추가 설정과 재부팅을 마친다.
5. Magisk에서 **Shell**에 슈퍼유저 권한을 준다(아래 `su` 명령에 필요). 이 GSI의 `su` 경로는 `/debug_ramdisk/su`이다.

## 3. 빌드

```powershell
powershell -ExecutionPolicy Bypass -File .\build_all.ps1          # PATH의 python 사용
```
- 결과물: `NX1FrameworkOverlay.apk`, `NX1SystemUIOverlay.apk`, `NX1LauncherOverlay.apk`, **`nx1_ui_overlays.zip`**
- 첫 실행 시 서명 키 `rro_key.pem`이 생성된다. 사전 설치 오버레이는 플랫폼 서명이 필요 없으므로 어떤 키든 상관없다.
- 서명 키, APK, zip은 `.gitignore`에 포함되어 있다.

## 4. 설치

```powershell
adb push nx1_ui_overlays.zip /data/local/tmp/
adb shell "/debug_ramdisk/su -c 'magisk --install-module /data/local/tmp/nx1_ui_overlays.zip'"
adb reboot
```
Magisk 앱의 모듈 → 저장소에서 설치로 zip을 선택해도 된다.

### 확인
```powershell
adb shell "cmd overlay list | grep nx1"                       # 세 개 모두 [x]
adb shell settings get system statusbar_extra_padding_start   # 14
adb shell wm density                                          # 269
adb shell getprop log.tag.surfaceflinger                      # S
```

### 제거
- Magisk 앱 → 모듈 → *NX1 UI overlays* 삭제 후 재부팅
- 부팅 스크립트가 바꾼 설정 복원:
  - `settings delete system statusbar_extra_padding_start`
  - `pm enable com.google.android.as.oss/com.google.android.apps.miphone.astrea.grpc.AstreaGrpcService`

---

## 5. 상세 내용

### 5.1 펀치홀 (`NX1FrameworkOverlay`, 대상 `android`)
```
config_mainBuiltInDisplayCutout =
  M -80,18 L 80,18 A 38,38 0 0 1 80,94 L -80,94 A 38,38 0 0 1 -80,18 Z
```
- 화면 사진으로 측정한 값이다. 540×1168 화면에서 알약 폭 약 231px, 세로 19~94px.
- 좌표는 화면 상단 중앙 기준 픽셀 단위다. 가로 ±118px(직선 ±80 + 반지름 38), 세로 18~94.
- 상태바 높이는 컷아웃 하단에 맞춰진다. 94px는 밀도 269에서 56dp이고, 시계와 아이콘이 펀치홀 양옆 같은 높이에 놓인다.
- GSI가 기본으로 켜는 가상 컷아웃(`cutout.emulation.hole`)은 충돌을 피하려고 부팅 스크립트에서 끈다.

### 5.2 SystemUI (`NX1SystemUIOverlay`, 대상 `com.android.systemui`)
| 리소스 | 값 | 효과 |
|---|---|---|
| `qs_header_height`<br>`qs_header_row_min_height`<br>`shade_header_system_icons_height`<br>`large_screen_shade_header_min_height` | 56dp | 알림창 헤더 높이를 상태바(94px)와 통일 |
| `qqs_layout_margin_top` | 44dp | 간이 빠른 설정 시작 위치를 헤더 바로 아래로 |
| `qs_panel_padding_top` | 108dp | 펼친 빠른 설정의 큰 시계 위치를 펀치홀 **아래**로 (세로 110~165px) |
| `qs_panel_padding` | 25dp | 알림창 헤더 좌우 여백 (시계 x ≈ 42px) |
| `lock_icon_padding` | 30px | 잠금화면 자물쇠 아이콘 크기 |

`statusbar_extra_padding_top`은 **쓰지 않는다.**

- 상태바 시계가 작아진다.
- 부팅 스크립트에서 삭제한다.

### 5.3 Pixel Launcher (`NX1LauncherOverlay`, 대상 `com.google.android.apps.nexuslauncher`)
| 리소스 | 기본값 | 변경값 |
|---|---|---|
| `enhanced_smartspace_text_size_title` | 18sp | 30sp |
| `enhanced_smartspace_text_size_small` | 14sp | 22sp |
| `enhanced_smartspace_icon_size` | 20dp | 32dp |

화면이 321×695dp로 작아서 런처가 홈 화면(At a Glance 포함)을 약 72%로 축소해 그린다.
그만큼 값을 키웠다.

### 5.4 Pixel Launcher 4×5 그리드 (별도 모듈 `nx1_launcher_grid`)
**원인**
- 런처(`GridOption$Companion`)의 그리드 선택 방식:
  - `res/xml/spec_row_count_4_col.xml`의 `<GridSize>` 중 `minDeviceWidthPx`/`minDeviceHeightPx` 조건을 만족하는 항목만 후보
  - 그중 열이 가장 많은 것, 그다음 행이 가장 많은 것을 고름
- 이 빌드는 4×4, 4×5, 4×6 모두 조건값이 `0`이다.
  어느 기기에서나 4×6이 선택된다.
- 6행이면 이 화면에서 칸 높이가 104px밖에 안 되고, 아이콘은 81px까지 줄어든다.

**해결**
- `patch_launcher_grid.py`로 런처 APK의 4×6 항목 `minDeviceHeightPx`를 999999로 바꾼다.
- RRO로는 불가능하다.
  런처 XML을 오버레이하면 `Invalid CellSpec found`로 런처가 종료된다.
- 패치 순서: 기존 서명 제거 → stored 항목 정렬(zipalign) → APK Signature Scheme v2로 재서명
- 모듈이 **원래 경로**(`/system/system_ext/priv-app/NexusLauncherRelease/`)를 덮어쓴다.
  그래서 기본 홈 앱과 QuickStep 제공자 지위가 그대로 유지된다.

```powershell
adb pull /system/system_ext/priv-app/NexusLauncherRelease/NexusLauncherRelease.apk nl.apk
python patch_launcher_grid.py nl.apk NexusLauncherRelease.apk 5
powershell -ExecutionPolicy Bypass -File .\make_launcher_module.ps1     # -> nx1_launcher_grid.zip
adb push nx1_launcher_grid.zip /data/local/tmp/
adb shell "/debug_ramdisk/su -c 'magisk --install-module /data/local/tmp/nx1_launcher_grid.zip'"
adb reboot
```
- 재부팅 후 결과:
  - 새 서명으로 정상 인식 (데이터 유지)
  - `TouchInteractionService`(QuickStep) 동작, 크래시 없음, At a Glance 정상
  - `inv.numRows: 5`, 칸 131px, 아이콘 99px, 앱 이름 22px
- 패치한 APK는 Google 바이너리이므로 **배포하지 말 것.**
  각자 기기에서 추출해 빌드한다.
- 원복: *NX1 Pixel Launcher 4x5 grid* 모듈 삭제 후 재부팅.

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
  - `AstreaGrpcService`가 `NoClassDefFoundError: android.system.virtualmachine.VirtualMachineDescriptor`로 종료된다.
  - 원인은 MT6768에 AVF/pKVM이 없기 때문이다.
  - 해당 서비스만 끄고 나머지 기능은 그대로 둔다.
- **surfaceflinger 로그**
  - Android 17 surfaceflinger와 vendor Mali GLES 드라이버가 버퍼 메타데이터를 요청한다.
  - Android 15 기준 vendor gralloc mapper(`/vendor/lib64/hw/mapper.mediatek.so`)는 이를 지원하지 않는다.
  - 호출 위치: `libGLES_mali.so`, `ScreenCaptureOutput::generateLuts`, `Layer::gatherBufferInfo`
  - mapper가 `UNSUPPORTED`를 반환하면서 `Failed to get metadata. Mapper error: 7`을 초당 약 137회 출력한다.
  - surfaceflinger CPU 사용량 측정:
    - 로그 출력 시: 코어 하나의 58~87%
    - 로그 끔: 약 33%
  - 호출 자체는 GSI나 vendor를 다시 빌드하지 않는 한 막을 수 없다.
    로그 태그만 꺼서 출력 비용을 없앴다.
  - 다른 surfaceflinger 로그도 함께 꺼진다.
    디버깅할 때는 `setprop log.tag.surfaceflinger ""`로 되돌린다.

### 5.6 Pixel Weather (`com.google.android.apps.weather`)
- GSI에는 앱 없이 `default-permissions_pixelweather.xml`만 들어 있다.
- 초기 설정 때 Play에서 설치됐다가 나중에 사라지는 경우가 있다.
- 이후 Play는 "기기와 호환되지 않음"으로 재설치를 막는다.
  - Play가 기기 모델로 걸러내기 때문이다.
  - GSI가 `com.google.android.feature.PIXEL_EXPERIENCE`를 선언하므로 앱 자체는 정상 동작한다.

설치:
1. APKMirror에서 arm64 번들(`.apkm`)을 받는다: *Pixel Weather → (arm64-v8a) (Android 15+) → Download APK Bundle*
2. 설치 전에 서명을 확인한다.
   모든 APK가 APKMirror에 표시된 인증서와 같아야 한다.
   (테스트 버전 1.1.20261012.1003342600: SHA-256 `7751c458da05ba9100ad73926e3e50aae3ca63183c6aaeb21d225883439f8aa1`)
   ```powershell
   python apkcert.py pixel_weather.apkm
   ```
3. 분할 APK 설치 (설치 출처를 Play로 지정):
   ```powershell
   Expand-Archive pixel_weather.apkm wx
   adb install-multiple -r -i com.android.vending (Get-ChildItem wx -Filter *.apk).FullName
   ```
- 일반 사용자 앱으로 설치되므로 재부팅 후에도 남는다.
- Play가 비호환으로 판단하는 동안은 자동 업데이트가 안 될 가능성이 높다.
  새 버전은 같은 방법으로 설치한다.

### 5.7 배터리
18시간 측정 결과 (화면 켜짐 1시간 48분):

| 항목 | 값 |
|---|---|
| 총 사용량 | 3178mAh 중 922mAh |
| 화면 켜짐 | 약 350mAh/h |
| 화면 꺼짐 | 약 17.5mAh/h (시간당 0.55%) |
| deep Doze 비율 | 화면 꺼진 시간의 83% |
| 온도 | CPU 45°C, 배터리 33°C |
| 크래시 | 없음 |

`dumpsys batterystats --charged`에서 확인한 소모 요인:

| 원인 | 내용 | 조치 |
|---|---|---|
| SystemUI `AudioIn` wakelock | EvoX "Now Playing"(`HybridMusicEngine`)<br>화면 꺼짐 상태에서도 마이크로 6초씩 녹음 | `adb shell settings put system now_playing_enabled 0`<br>(EvoX 설정에서 다시 켜기 가능) |
| `com.android.devicelockcontroller` | 할부 기기 확인 작업<br>10분 제한까지 실행<br>18시간 중 약 20분, 영향 작음 | `cmd appops set com.android.devicelockcontroller RUN_ANY_IN_BACKGROUND ignore`<br>보호된 패키지라 `pm disable-user`·컴포넌트 비활성화 불가<br>대기 제외 앱이라 효과 불확실 |
| `wlan0` 깨우기 | 화면 꺼짐 시 분당 약 3회<br>APF 정상(`mcast: DROP`), VPN 없음<br>남은 건 유니캐스트 트래픽 | 조치 없음 |

부하 평균이 항상 16 안팎으로 나오는 건 배터리와 관계없다.

- MediaTek Wi-Fi 커널 스레드(`hif_thread`, `main_thread`)가 대기 상태로 집계되기 때문이다.
- 실제 CPU 유휴율은 약 78%다.

appops 설정은 **재부팅하면 초기화된다.**
Magisk 부팅 스크립트로 유지한다:
```sh
# root로 실행 (adb shell /debug_ramdisk/su), 줄바꿈은 LF
mkdir -p /data/adb/service.d
printf '#!/system/bin/sh\nuntil [ "$(getprop sys.boot_completed)" = 1 ]; do sleep 5; done\nsleep 20\ncmd appops set com.android.devicelockcontroller RUN_ANY_IN_BACKGROUND ignore\n' > /data/adb/service.d/nx1_devicelock.sh
chmod 755 /data/adb/service.d/nx1_devicelock.sh
```

### 5.8 루팅 숨김과 Play Integrity
루팅을 직접 검사하는 앱(은행 앱 등) 대응:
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
- 적용 후 재부팅한다.
- 루팅 때문에 실행되지 않는 앱은 같은 방식으로 DenyList에 추가한다.
- 이 GSI는 `user` 빌드인데도 `ro.debuggable=1`이다.
  `verifiedbootstate=green`, `flash.locked=1`은 이미 순정값으로 나온다.

**Play Integrity 결과**

| 등급 | 결과 | 비고 |
|---|---|---|
| BASIC | 통과 | 롬 내장 Play Integrity 기능(EvoX 설정) 사용 시<br>미사용 시 전부 *UNEVALUATED* (`deviceAttributes: {}`) |
| DEVICE | 실패 | TEE에 증명 키 없음 |
| STRONG | 실패 | TEE에 증명 키 없음 |

Magisk 모듈로는 어느 등급도 해결되지 않는다.

DEVICE·STRONG이 안 되는 원인:

- TrustKernel KeyMint3가 키 증명 때마다 `ensure_keybox failed`를 출력한다.
  (`ATTESTATION_KEYS_NOT_PROVISIONED`, -74)
- 이 기기는 원격 키 프로비저닝(RKP)을 쓰는데, GSI에서는 꺼져 있고 서버 주소도 없다.
- 아래 명령으로 켜면 Google 서버까지는 연결된다.
  ```sh
  device_config put remote_key_provisioning_native enable_rkpd true
  resetprop remote_provisioning.hostname remoteprovisioning.googleapis.com
  ```
- 하지만 TEE가 CSR 생성을 거부한다.
  `Device not authorized to make request TA call` (`vendor.trustkernel.rkp.uploaded=false`)

효과 없었던 방법:

- PlayIntegrityFork v19
  - Pixel canary fingerprint, first API 32, `spoofProvider`, `spoofVendingSdk` 모두 시도
- TrickyStore 1.4.1 + AOSP 기본 소프트웨어 keybox
- 남은 방법은 유출 keybox뿐이고, 여기서는 다루지 않는다.

영향:

- DEVICE·STRONG 무결성을 요구하는 앱은 실행되지 않는다.
- 예: Claude 앱은 Play에서 설치했는데도 "Play에서 설치되지 않음"으로 나온다.
- TEE 키가 언락 때 지워진 건지 원래 없던 건지는 확인하지 못했다.
  순정 TEE 관련 파티션 백업이 있어야 판단할 수 있다.

---

## 6. 오버레이 구조 (다른 기기에 적용할 때)

**오버레이를 일반 앱으로 설치하지 않는 이유**

- SystemUI와 framework는 `<overlayable>`을 선언하지 않는다.
- 그래서 `/data`에 설치한 RRO는 플랫폼 서명이 없으면 거부된다.
- 반면 `/product/overlay`에 **사전 설치된** 오버레이는 서명과 관계없이 신뢰된다.
- 그래서 Magisk로 그 경로에 마운트한다.

**`isStatic="true"`**

- 정적 사전 설치 오버레이는 부팅할 때마다 자동으로 켜지고 끌 수 없다.
- 이 속성이 없으면 재부팅 후 꺼진 상태로 시작한다.

**`cmd overlay fabricate`를 쓰지 않는 이유**

- fabricated 오버레이는 데이터 타입 16~31만 지원해 dimension 값을 넣을 수 없다.
- 재부팅하면 사라진다.

**도구**

- `build_rro.py`는 최소 구성 APK를 직접 생성한다.
  - 바이너리 `AndroidManifest.xml` (`<overlay targetPackage=… priority=10 isStatic=true>`)
  - `dimen`/`string` 항목을 담은 `resources.arsc` (stored, 4바이트 정렬)
  - APK Signature Scheme v2 블록
  - 사용법: `python build_rro.py out.apk <대상 패키지> <오버레이 패키지> dimen/NAME=12dp string/NAME=text ...`
- 리소스 이름 찾기
  - `python dimens.py <app.apk> <정규식>`: APK의 dimen 목록
  - `python axml_dump.py <app.apk> res/layout/x.xml`: 컴파일된 XML을 리소스 이름까지 풀어서 출력

### 한계
- **런처 XML은 오버레이할 수 없다.**
  - Pixel Launcher XML(예: `spec_handheld_workspace_cell_4_col.xml`)을 RRO로 바꾸면 런처가 종료된다 (`Invalid CellSpec found`).
  - 오버레이 XML의 커스텀 속성 ID가 해석되지 않아 값이 모두 0으로 읽히기 때문이다.
  - 아이콘 크기는 칸 높이에 묶여 있으므로 행 수를 줄이는 게 실제 해결책이다 (5.4).
- 화면 밀도를 올려도 런처에는 효과가 없다.
  - 행은 6개 그대로이고 아이콘만 더 작아진다 (300에서 테스트).
- 통화/VoLTE/IMS는 통신사·vendor 영역이라 여기서 다루지 않는다.
  [설치 가이드 8장](INSTALL.ko.md#8-lg-u-volte) 참고.

## 7. adb 팁
- `adb root` 상태에서는 `cmd`/`settings`/`pm`이 *Failed transaction*으로 실패한다.
  - adbd가 `u:r:su:s0`로 실행되어 SELinux가 fd 사용을 막기 때문이다.
  - `adb unroot` 후, root가 필요한 명령은 `/debug_ramdisk/su -c`로 실행한다.
- PowerShell은 `adb shell "..."` 안의 `$(...)`, `[`, `{`를 망가뜨린다.
  - `.sh` 파일로 만들어 push한 뒤 실행한다.
  - CRLF는 `sed -i 's/\r$//'`로 먼저 제거한다.
