# BlueFox NX1: 부트로더 언락 → EvoX GSI → Magisk

[English](INSTALL.md) | **한국어**

2026년 12월, NX1 두 대(미국판 `B1USA`, 유럽판 `EEA`)에서 진행한 과정이다.
설치를 마친 뒤 [UI 수정 가이드](UI_FIXES.ko.md)를 적용한다.

> **주의**
> - 언락하면 **모든 데이터가 초기화**된다.
> - NX1은 **순정 펌웨어가 공개되어 있지 않다.** (제조사에 요청해야 받을 수 있음)
>   `super`를 덮어쓰면 직접 만든 백업 외에는 복구할 방법이 없다.
> - **Play Integrity**는 롬 내장 기능으로 BASIC만 통과한다.
>   DEVICE·STRONG이 필요한 앱은 쓸 수 없고, Magisk 모듈로도 해결되지 않는다. (9장)
> - Windows 기준이다.
>   Linux에서도 동일하며 Windows 드라이버 부분만 건너뛰면 된다.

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

펌웨어는 `BF001`(B1USA)과 `BF001_EEA` 두 가지를 확인했다.

- 서로 이미지가 **호환되지 않는다.**
- 필요한 이미지는 자기 기기에서 추출해야 한다.

## 2. 준비물

- [platform-tools](https://developer.android.com/tools/releases/platform-tools) (`adb`, `fastboot`)
- Python 3, `pip install pycryptodome` (이 저장소의 빌드 스크립트용)
- 파티션 백업용 (선택)
  - [mtkclient](https://github.com/bkerler/mtkclient) (별도 virtualenv 권장)
  - Windows는 [UsbDk](https://github.com/daynix/UsbDk)도 설치
- GSI: [Doze-off/EvoX_treble 릴리스](https://github.com/Doze-off/EvoX_treble/releases)의 **arm64 GApps** 빌드
  - 테스트 버전: Evolution X 12.4, Android 17, 태그 `2026-12-01`
  - Android 16 빌드도 이 vendor와 호환된다.
- [Magisk](https://github.com/topjohnwu/Magisk/releases) (v31.1에서 테스트)

### Windows USB 인식 문제

| 모드 | USB ID | 증상 | 해결 |
|---|---|---|---|
| 안드로이드(adb) | `0E8D:201C` | 장치 인식은 되지만 `adb devices` 목록 비어 있음 | `$env:ADB_LIBUSB='1'; adb kill-server; adb start-server`<br>자주 끊기면 USB 선택적 절전 모드 끄기 |
| 부트로더(fastboot) | `0E8D:201C` | libusb/WinUSB 드라이버(Zadig 등) 설치 시 `fastboot devices` 목록 비어 있음 | 아래 레지스트리 수정 후 재연결 |
| fastbootd | `18D1:4EE0` | `fastboot reboot fastboot` 후 인식 안 됨 | Google USB 드라이버(`android_winusb.inf`) 설치 후 재연결 |
| BROM | `0E8D:0003` | 기본 libusb 백엔드에서 "Access denied"<br>큰 파티션 읽기 중 USB I/O 오류 | mtkclient가 UsbDk로 자동 전환<br>허브 없이 본체 후면 USB 2.0 포트 사용<br>큰 파티션은 분할 읽기 (3장) |
| Preloader | `0E8D:2000` | 드라이버 없음, mtkclient 사용 불가 | BROM 모드 사용 |

부트로더 모드 레지스트리 수정 (관리자 PowerShell):
```powershell
Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Enum\USB\VID_0E8D&PID_201C\<instance>\Device Parameters' -Name DeviceInterfaceGUIDs -Type MultiString -Value '{F72FE0D4-CBCB-407D-8814-9ED673D0DD6B}'
```
- 드라이버를 다시 설치하면 값이 초기화되므로 다시 적용한다.
- Google 드라이버(`android_winusb.inf`)에는 이 ID가 없어 쓸 수 없다.

## 3. 백업 (권장)

언락 전에 최소한 기기별 고유 파티션은 mtkclient로 백업해 둔다.
IMEI와 보정 데이터가 들어 있어 다른 기기에서 가져올 수 없다.

**BROM 진입**

1. mtkclient 명령을 먼저 실행한다.
2. 폰 **전원을 끈 상태**에서 **볼륨 업 + 볼륨 다운**을 누른 채 USB를 연결한다.
3. BROM에서는 화면이 꺼진 상태로 유지된다.

```powershell
python mtk.py printgpt
python mtk.py r nvram,nvdata,nvcfg,protect1,protect2,proinfo,persist,seccfg nvram.bin,nvdata.bin,nvcfg.bin,protect1.bin,protect2.bin,proinfo.bin,persist.bin,seccfg.bin
python mtk.py r vbmeta_a,vbmeta_system_a,vbmeta_vendor_a,init_boot_a,boot_a,vendor_boot_a vbmeta_a.bin,vbmeta_system_a.bin,vbmeta_vendor_a.bin,init_boot_a.bin,boot_a.bin,vendor_boot_a.bin
```

**super 백업**

`super`는 9GB(`0x240000000`)다.
연결이 끊기면 256MB씩 나눠 읽은 뒤 합친다.
```powershell
python mtk.py ro super 0x0 0x10000000 super.part00      # 다음: 0x10000000, 0x20000000, ... 총 36개
```
- 합친 파일 크기가 GPT의 super 크기와 같은지 확인한다.
- 오프셋 `0x1000`에 LP 메타데이터 매직 `67446c61`이 있는지 확인한다.
- 모든 파일의 SHA-256을 기록해 둔다.
- **NX1은 한 대만 연결한다.**
  BROM은 시리얼을 알려주지 않으므로 어느 기기의 덤프인지는 해시로만 구분할 수 있다.

## 4. 부트로더 언락

1. 설정 → 휴대전화 정보 → *빌드 번호* 7회 탭
2. 개발자 옵션에서 **OEM 잠금 해제**와 **USB 디버깅**을 켠다.
   - `adb shell getprop sys.oem_unlock_allowed` 결과가 `1`이면 된다.
3. 앱과 데이터를 백업한다.
   - 루트 없이는 APK만 추출할 수 있다. (`pm path <패키지>`)
   - 데이터는 각 앱의 내보내기 기능을 쓴다. (OTP, VPN 설정 등)
4. 언락:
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

**vbmeta**

- **자기 기기의** 이미지(3장)를 쓴다.
- 한 대는 다른 변형의 `vbmeta_a`로 플래시했는데, 검증을 꺼서 부팅은 됐다.
  그래도 자기 이미지를 쓰는 게 맞다.
- Google의 빈 `vbmeta.img`도 된다.

**주의**

- `boot`, `init_boot`, `vendor_boot`, `vbmeta_vendor`, 모뎀, `nv*` 파티션은 건드리지 않는다.
- 부트로더를 **다시 잠그지 않는다.**
- 플래시 중 나오는 "fetch super unknown command"는 무시해도 된다.

**결과**

- Evolution X 17.0 v12.4, Android 17
- 부트로더가 언락된 상태지만 EvoX가 순정 fingerprint와 `locked`, `green`을 보고한다.

## 6. Magisk 루팅

1. **자기 기기의** 순정 `init_boot_a`를 준비한다.
   - 3장에서 백업했으면 그것을 쓴다.
   - 없으면 BROM에서 `python mtk.py r init_boot_a init_boot_a.img`로 추출한다.
   - SHA-256을 확인한다. 다른 기기의 이미지나 이미 패치된 이미지는 쓸 수 없다.
2. `init_boot_a.img`와 `Magisk-v31.1.apk`를 폰에 복사한다.
3. Magisk 설치 후 *설치 → 파일 선택 및 패치*를 진행한다.
4. 패치된 이미지를 플래시한다:
   ```powershell
   adb pull /sdcard/Download/magisk_patched-XXXX.img
   adb reboot bootloader
   fastboot flash init_boot_a magisk_patched-XXXX.img
   fastboot reboot
   ```
5. Magisk를 한 번 실행하면 재부팅된다.
6. Shell에 슈퍼유저 권한을 준다.
   `su` 경로는 `/debug_ramdisk/su`이다.

### adb shell 관련 문제

**`Failed transaction (2147483646)`**

- `pm`, `am`, `wm`, `settings`, `cmd`가 실패하고 logcat에 `translate fd failed`가 나온다.
- binder가 adb의 표준 입출력을 넘기지 못해서다.
- 리다이렉트하면 된다:
  ```sh
  cmd overlay list </dev/null >/data/local/tmp/o.txt 2>&1; cat /data/local/tmp/o.txt
  ```

**`adb root` 후 실패**

- 같은 명령이 다른 이유로 실패한다.
- adbd가 `u:r:su:s0`로 실행되어 SELinux가 fd 사용을 막기 때문이다.
- `adb unroot` 후 `/debug_ramdisk/su -c`를 쓴다.

## 7. UI 수정

[UI 수정 가이드](UI_FIXES.ko.md)의 Magisk 모듈을 빌드해 설치한다.

포함 항목:

- 펀치홀 컷아웃
- 상태바, 알림창 헤더
- 런처 4×5 그리드
- Private Compute Services 오류
- surfaceflinger 로그
- Pixel Weather
- 배터리 설정

## 8. LG U+ VoLTE

GSI를 올리면 `system`/`system_ext`에 있던 아래 구성 요소가 교체된다.
vendor의 IMS 데몬은 남는다.

- MediaTek IMS 앱 (`com.mediatek.ims`)
- 전화 서비스 (`MtkTeleService`)
- MediaTek 텔레포니 프레임워크

**설정**

1. 설정 → Treble settings → IMS features
2. MediaTek IMS APK를 설치한다.
3. *Request IMS network*를 켠다.
   *Force 4G calling*은 처음엔 꺼 둔다.
4. IMS 앱의 배터리 사용을 '제한 없음'으로 바꾸고 재부팅한다.

**APN**

순정 APN이다. 없으면 추가한다.

- 모두 MCC 450 / MNC 06, IPv4/IPv6
- MVNO 항목 없음 (알뜰폰 유심도 동일)

| 이름 | APN | 유형 | 비고 |
|---|---|---|---|
| LGU | internet.lguplus.co.kr | default,supl | |
| LGU IMS | ims | ims,mms | MMSC `http://omammsc.uplus.co.kr:9084` |
| LGU Tethering | tethering.lguplus.co.kr | dun | 로밍 프로토콜 IP |
| LGU Emergency | emergency.lguplus.co.kr | emergency | UI 미표시 |
| LGU IA | (빈 값) | ia | UI 미표시 |

**참고**

- LG U+는 3G 음성과 CDMA가 없다.
  통화가 되면 VoLTE가 동작하는 것이다.
- 발신은 되는데 수신 전화가 부재중으로 빠지면 IMS APN의 `profile_id`를 2로 설정한다.
  ([TrebleDroid issue #200](https://github.com/TrebleDroid/treble_experimentations/issues/200))
- SIM 2 VoLTE는 안 될 수 있다.
  순정은 MediaTek 듀얼 IMS(`persist.vendor.mims_support=2`)를 쓰는데 GSI에는 없다.

## 9. 알려진 문제

| 항목 | 상태 |
|---|---|
| Play Integrity | **BASIC 통과**: 롬 내장 Play Integrity 기능(EvoX 설정) 사용 시<br>**DEVICE·STRONG 실패**: TEE(TrustKernel KeyMint)에 증명 키 없음 (`ensure_keybox failed`, -74), 원격 키 프로비저닝 거부<br>모듈(PlayIntegrityFork, TrickyStore) 효과 없음<br>상세: [UI 수정 가이드 5.8](UI_FIXES.ko.md#58-루팅-숨김과-play-integrity) |
| 빠지는 순정 앱 | MediaTek 카메라 (GSI 카메라는 vendor HAL로 동작)<br>FM 라디오, 엔지니어 모드, 예약 전원 켜기/끄기<br>IR 리모컨 앱, MiraVision, DuraSpeed |
| GPS | MediaTek LPPe 등 위치 보조 서비스 없음<br>첫 측위 지연 가능 |
| 배터리 | 문제없음<br>화면 꺼짐 시 시간당 0.55%, deep Doze 83%<br>상세: [UI 수정 가이드 5.7](UI_FIXES.ko.md#57-배터리) |
| DSU | 사용 불가<br>GSI 테스트는 직접 플래시 |

## 10. 순정 복구

부트로더 모드에서 3장의 백업을 플래시한다:
```powershell
fastboot flash vbmeta_a vbmeta_a.bin
fastboot flash vbmeta_system_a vbmeta_system_a.bin
fastboot flash init_boot_a init_boot_a.bin
fastboot flash super super_full.img
fastboot -w
```
`super` 백업이 없으면 제조사에서 자기 기기 변형에 맞는 순정 펌웨어를 받아야 한다.
