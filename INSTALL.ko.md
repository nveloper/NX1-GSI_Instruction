# BlueFox NX1: 부트로더 언락 → EvoX GSI → Magisk

[English](INSTALL.md) | **한국어**

2026년 12월, NX1 두 대(미국판 `B1USA`, 유럽판 `EEA`)에서 진행한 과정입니다.
설치를 마친 뒤에는 [UI 수정 가이드](UI_FIXES.ko.md)를 적용하면 됩니다.

> **시작 전에**
> - 언락하면 **모든 데이터가 초기화**됩니다.
> - `super`를 덮어쓰고 나면 백업이나 같은 변형의 순정 펌웨어가 있어야 되돌릴 수 있습니다. 3장의 백업을 미리 해 두는 걸 권장합니다.
> - **Play Integrity**는 롬 내장 기능으로 BASIC까지만 통과합니다. DEVICE·STRONG이 필요한 앱은 쓸 수 없고, Magisk 모듈로도 해결되지 않습니다 (9장).
> - Windows 기준으로 작성했습니다. Linux도 똑같이 진행하면 되고, Windows 드라이버 관련 내용만 건너뛰면 됩니다.

## 1. 기기 정보

| 항목 | 값 |
|---|---|
| SoC | MT6768 (Helio G85 계열, BROM HW code `0x707`) |
| 순정 OS | Android 15 (`AP3A.240905.015.A2`)<br>vendor API `202404`, VNDK 없음 |
| Treble | 지원 (arm64) |
| 파티션 | A/B (순정은 `_a` 슬롯)<br>동적 파티션, 압축 Virtual A/B |
| vbmeta | `vbmeta`, `vbmeta_system`, `vbmeta_vendor` (모두 A/B) |
| 부트 | `boot`<br>`init_boot` (루팅 패치 대상)<br>`vendor_boot` (recovery 포함) |
| 화면 | 540×1168, 밀도 269, 알약형 펀치홀 |
| 배터리 | 3178mAh (power profile 기준) |

펌웨어는 `BF001`(B1USA)과 `BF001_EEA` 두 가지가 확인됐고, 서로 이미지가 호환되지 않습니다.
필요한 이미지는 반드시 본인 기기에서 추출해서 쓰세요.

## 2. 준비물

- [platform-tools](https://developer.android.com/tools/releases/platform-tools) (`adb`, `fastboot`)
- Python 3, `pip install pycryptodome` (이 저장소의 빌드 스크립트용)
- 파티션 백업용(선택): [mtkclient](https://github.com/bkerler/mtkclient)
  - virtualenv를 따로 만들어 설치하는 걸 권장합니다.
  - Windows는 [UsbDk](https://github.com/daynix/UsbDk)도 설치해야 합니다.
- GSI: [Doze-off/EvoX_treble 릴리스](https://github.com/Doze-off/EvoX_treble/releases)의 **arm64 GApps** 빌드
  - Evolution X 12.4 (Android 17, 태그 `2026-12-01`)로 테스트했습니다.
  - Android 16 빌드도 이 vendor와 맞습니다.
- [Magisk](https://github.com/topjohnwu/Magisk/releases) (v31.1로 테스트)

### Windows에서 기기가 안 잡힐 때

| 모드 | USB ID | 증상 | 해결 |
|---|---|---|---|
| 안드로이드(adb) | `0E8D:201C` | 장치는 인식되나 `adb devices` 목록 비어 있음 | `$env:ADB_LIBUSB='1'; adb kill-server; adb start-server`<br>자주 끊기면 USB 선택적 절전 모드 끄기 |
| 부트로더(fastboot) | `0E8D:201C` | libusb/WinUSB 드라이버(Zadig 등) 설치 시 `fastboot devices` 목록 비어 있음 | 아래 레지스트리 수정 후 재연결 |
| fastbootd | `18D1:4EE0` | `fastboot reboot fastboot` 후 인식 안 됨 | Google USB 드라이버(`android_winusb.inf`) 설치 후 재연결 |
| BROM | `0E8D:0003` | 기본 libusb 백엔드에서 "Access denied"<br>큰 파티션 읽기 중 USB I/O 오류 | mtkclient가 UsbDk로 자동 전환<br>허브 없이 본체 후면 USB 2.0 포트 사용<br>큰 파티션은 분할 읽기 (3장) |
| Preloader | `0E8D:2000` | 드라이버 없음, mtkclient 사용 불가 | BROM 모드 사용 |

부트로더 모드에서 fastboot가 안 잡히면 관리자 PowerShell에서 아래 명령을 실행하고 케이블을 다시 꽂으면 됩니다.
```powershell
Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Enum\USB\VID_0E8D&PID_201C\<instance>\Device Parameters' -Name DeviceInterfaceGUIDs -Type MultiString -Value '{F72FE0D4-CBCB-407D-8814-9ED673D0DD6B}'
```
드라이버를 다시 설치하면 값이 초기화되니 그때마다 다시 적용해야 합니다.
Google 드라이버(`android_winusb.inf`)에는 이 장치 ID가 없어서 대신 쓸 수 없습니다.

## 3. 백업 (권장)

언락 전에 최소한 기기 고유 파티션은 mtkclient로 백업해 두세요.
IMEI와 보정 데이터가 들어 있어서 다른 기기 것으로는 대체할 수 없습니다.

**BROM 진입 방법**

mtkclient 명령을 먼저 실행해 둔 상태에서, 폰 **전원을 끄고 볼륨 업 + 볼륨 다운**을 누른 채로 USB를 연결합니다.
BROM 모드에서는 화면이 꺼진 상태 그대로 유지됩니다.

```powershell
python mtk.py printgpt
python mtk.py r nvram,nvdata,nvcfg,protect1,protect2,proinfo,persist,seccfg nvram.bin,nvdata.bin,nvcfg.bin,protect1.bin,protect2.bin,proinfo.bin,persist.bin,seccfg.bin
python mtk.py r vbmeta_a,vbmeta_system_a,vbmeta_vendor_a,init_boot_a,boot_a,vendor_boot_a vbmeta_a.bin,vbmeta_system_a.bin,vbmeta_vendor_a.bin,init_boot_a.bin,boot_a.bin,vendor_boot_a.bin
```

**super 백업**

`super`는 9GB(`0x240000000`)라 한 번에 읽다가 끊기는 경우가 많습니다.
256MB씩 나눠 읽은 다음 합치면 됩니다.
```powershell
python mtk.py ro super 0x0 0x10000000 super.part00      # 다음: 0x10000000, 0x20000000, ... 총 36개
```
합친 뒤에는 파일 크기가 GPT의 super 크기와 같은지, 오프셋 `0x1000`에 LP 메타데이터 매직 `67446c61`이 있는지 확인하세요.
모든 파일의 SHA-256도 기록해 두는 게 좋습니다.

BROM은 시리얼을 알려 주지 않기 때문에 어느 기기에서 뜬 덤프인지는 해시로만 구분할 수 있습니다.
**NX1은 한 대만 연결**해서 작업하세요.

## 4. 부트로더 언락

1. 설정 → 휴대전화 정보에서 *빌드 번호*를 7번 탭합니다.
2. 개발자 옵션에서 **OEM 잠금 해제**와 **USB 디버깅**을 켭니다.
   `adb shell getprop sys.oem_unlock_allowed` 결과가 `1`이면 됩니다.
3. 앱과 데이터를 백업합니다.
   루트가 없으면 APK만 뽑을 수 있으니(`pm path <패키지>`), 데이터는 각 앱의 내보내기 기능을 쓰세요 (OTP, VPN 설정 등).
4. 언락합니다.
   ```powershell
   adb reboot bootloader
   fastboot devices                 # Windows에서 안 보이면 2장 참고
   fastboot flashing unlock         # 폰에서 볼륨 업으로 확인
   fastboot getvar unlocked         # yes
   ```

## 5. GSI 설치

```powershell
fastboot getvar current-slot                                   # a
fastboot --disable-verity --disable-verification flash vbmeta_a vbmeta_a.bin
fastboot --disable-verity --disable-verification flash vbmeta_system_a vbmeta_system_a.bin
fastboot reboot fastboot                                       # fastbootd, 필요하면 재연결 (2장)
fastboot getvar is-userspace                                   # yes
fastboot getvar snapshot-update-status                         # none
fastboot delete-logical-partition product_a                    # system_a 785MB, GSI 약 4GB
fastboot erase system_a
fastboot flash system_a system.img                             # sparse 16개로 전송, 약 2분 30초
fastboot -w                                                    # raw/cache 경고는 무시
fastboot reboot
```

`vbmeta`는 3장에서 백업한 본인 기기 이미지를 쓰는 게 좋습니다.
한 대는 다른 변형의 `vbmeta_a`로 플래시했는데, 검증을 꺼 둔 상태라 부팅은 됐습니다. 그래도 본인 것을 쓰는 게 깔끔하고, Google의 빈 `vbmeta.img`를 써도 됩니다.

그 밖에 주의할 점입니다.
- `boot`, `init_boot`, `vendor_boot`, `vbmeta_vendor`, 모뎀, `nv*` 파티션은 건드리지 마세요.
- 부트로더는 **다시 잠그면 안 됩니다.**
- 플래시 중에 나오는 "fetch super unknown command"는 무시해도 됩니다.

설치하면 Evolution X 17.0 v12.4 (Android 17)로 부팅됩니다.
부트로더가 풀린 상태인데도 EvoX가 순정 fingerprint와 `locked`, `green`으로 보고해 줍니다.

## 6. Magisk 루팅

1. **본인 기기의** 순정 `init_boot_a`를 준비합니다.
   3장에서 백업했다면 그 파일을 쓰고, 없으면 BROM에서 `python mtk.py r init_boot_a init_boot_a.img`로 뽑으면 됩니다.
   다른 기기 이미지나 이미 패치된 이미지는 안 되니 SHA-256으로 꼭 확인하세요.
2. `init_boot_a.img`와 `Magisk-v31.1.apk`를 폰에 복사하고, Magisk를 설치한 뒤 *설치 → 파일 선택 및 패치*로 패치합니다.
3. 패치된 이미지를 플래시합니다.
   ```powershell
   adb pull /sdcard/Download/magisk_patched-XXXX.img
   adb reboot bootloader
   fastboot flash init_boot_a magisk_patched-XXXX.img
   fastboot reboot
   ```
4. Magisk를 한 번 실행하면 추가 설정 후 재부팅됩니다.
   이후 Shell에 슈퍼유저 권한을 주면 되고, `su` 경로는 `/debug_ramdisk/su`입니다.

### adb shell 명령이 실패할 때

**`Failed transaction (2147483646)`**

`pm`, `am`, `wm`, `settings`, `cmd`가 이 오류로 실패하고 logcat에 `translate fd failed`가 찍히는 경우입니다.
binder가 adb의 표준 입출력을 넘기지 못해서 생기는 문제라, 입출력을 파일로 돌리면 해결됩니다.
```sh
cmd overlay list </dev/null >/data/local/tmp/o.txt 2>&1; cat /data/local/tmp/o.txt
```

**`adb root` 이후 실패**

`adb root` 상태에서는 adbd가 `u:r:su:s0`로 돌기 때문에 SELinux가 fd 사용을 막아서 같은 명령이 실패합니다.
`adb unroot`로 되돌리고 `/debug_ramdisk/su -c`로 실행하세요.

## 7. UI 수정

[UI 수정 가이드](UI_FIXES.ko.md)를 보고 Magisk 모듈을 빌드해서 설치하면 됩니다.
펀치홀 컷아웃, 상태바·알림창 헤더, 런처 4×5 그리드, Private Compute Services 오류, surfaceflinger 로그, Pixel Weather, 배터리 설정이 들어 있습니다.

## 8. LG U+ VoLTE (참고, 미적용)

이 가이드에서는 IMS 패치를 적용하지 않았습니다. 아래는 조사해 둔 내용입니다.

순정의 MediaTek IMS 앱(`com.mediatek.ims`), 전화 서비스(`MtkTeleService`), MediaTek 텔레포니 프레임워크는 `system`/`system_ext`에 있어서 GSI로 바꾸면 함께 빠집니다.
vendor 쪽 IMS 데몬은 그대로 남습니다.

TrebleDroid 계열 GSI에서는 보통 설정 → Treble settings → IMS features에서 MediaTek IMS APK를 설치하고 *Request IMS network*를 켜는 방식으로 적용합니다.

순정 APN은 아래와 같습니다. 모두 MCC 450 / MNC 06, IPv4/IPv6이고 MVNO 항목이 없어서 알뜰폰 유심도 그대로 씁니다.

| 이름 | APN | 유형 | 비고 |
|---|---|---|---|
| LGU | internet.lguplus.co.kr | default,supl | |
| LGU IMS | ims | ims,mms | MMSC `http://omammsc.uplus.co.kr:9084` |
| LGU Tethering | tethering.lguplus.co.kr | dun | 로밍 프로토콜 IP |
| LGU Emergency | emergency.lguplus.co.kr | emergency | UI 미표시 |
| LGU IA | (빈 값) | ia | UI 미표시 |

알아 두면 좋은 점입니다.
- LG U+는 3G 음성망과 CDMA가 없어서, 통화가 된다면 VoLTE가 동작하는 겁니다.
- 발신은 되는데 수신이 부재중으로 빠지는 증상은 IMS APN의 `profile_id`를 2로 바꾸면 해결된다는 보고가 있습니다 ([TrebleDroid issue #200](https://github.com/TrebleDroid/treble_experimentations/issues/200)).
- 순정은 MediaTek 듀얼 IMS(`persist.vendor.mims_support=2`)를 쓰는데 GSI에는 이 기능이 없어서, SIM 2 VoLTE는 안 될 수 있습니다.

## 9. 알려진 문제

| 항목 | 상태 |
|---|---|
| Play Integrity | **BASIC 통과**: 롬 내장 Play Integrity 기능(EvoX 설정) 사용 시<br>**DEVICE·STRONG 실패**: TEE(TrustKernel KeyMint)에 증명 키 없음 (`ensure_keybox failed`, -74), 원격 키 프로비저닝 거부<br>모듈(PlayIntegrityFork, TrickyStore) 효과 없음<br>상세: [UI 수정 가이드 5.8](UI_FIXES.ko.md#58-루팅-숨김과-play-integrity) |
| VoLTE | 미적용 (8장 참고) |
| 빠지는 순정 앱 | MediaTek 카메라 (GSI 카메라는 vendor HAL로 동작)<br>FM 라디오, 엔지니어 모드, 예약 전원 켜기/끄기<br>IR 리모컨 앱, MiraVision, DuraSpeed |
| GPS | MediaTek LPPe 등 위치 보조 서비스 없음<br>첫 측위 지연 가능 |
| 배터리 | 문제없음<br>화면 꺼짐 시 시간당 0.55%, deep Doze 83%<br>상세: [UI 수정 가이드 5.7](UI_FIXES.ko.md#57-배터리) |
| DSU | 사용 불가<br>GSI 테스트는 직접 플래시 |

## 10. 순정 복구

부트로더 모드에서 3장에서 만든 백업을 플래시하면 됩니다.
```powershell
fastboot flash vbmeta_a vbmeta_a.bin
fastboot flash vbmeta_system_a vbmeta_system_a.bin
fastboot flash init_boot_a init_boot_a.bin
fastboot flash super super_full.img
fastboot -w
```
`super` 백업이 없다면 본인 기기 변형에 맞는 순정 펌웨어가 필요합니다.
