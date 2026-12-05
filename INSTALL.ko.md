# BlueFox NX1: 부트로더 언락 → EvoX GSI → Magisk

[English](INSTALL.md)

NX1 두 대(미국판 `B1USA`, 유럽판 `EEA`)에서 2026년 12월에 실제로 진행한 순서입니다.
이 가이드를 마친 뒤 [README.md](README.md)의 UI 수정을 적용하세요.

> **먼저 읽어 주세요**
> * 언락하면 **기기 데이터가 모두 지워집니다.**
> * NX1은 **순정 펌웨어가 공개돼 있지 않습니다**(제조사에 요청해야 받을 수 있음). `super`를 덮어쓴 뒤에는 직접 만든
>   백업으로만 되돌릴 수 있습니다.
> * **Play Integrity**: BASIC은 GSI 롬에 내장된 무결성 기능으로만 통과됩니다. DEVICE와 STRONG은 통과되지 않아서, 이를 요구하는 앱은
>   동작하지 않습니다. Magisk 모듈로는 안 됩니다. 9장 참고.
> * 모든 작업은 Windows PC 기준입니다. Linux도 되며, 그 경우 Windows 드라이버 항목은 건너뛰세요.

## 1. 기기 정보

| 항목 | 값 |
|---|---|
| SoC | MediaTek Helio G85 계열, MT6768 (BROM HW code `0x707`) |
| 순정 OS | Android 15 (`AP3A.240905.015.A2`), vendor API `202404`, VNDK 없음 |
| Treble | 지원, arm64 |
| 파티션 | A/B(순정은 `_a`로 부팅), 동적 파티션, 압축 Virtual A/B |
| vbmeta | `vbmeta`, `vbmeta_system`, `vbmeta_vendor` (모두 A/B) |
| 부트 | `boot`, `init_boot`(루팅 패치 대상), `vendor_boot`(recovery 포함) |
| 화면 | 540×1168, 밀도 269, 알약 모양 펀치홀 |
| 배터리 | 전력 프로파일 3178mAh |

확인된 펌웨어 변형: `BF001`(B1USA), `BF001_EEA`. 두 변형의 이미지는 **서로 호환되지 않습니다.** 필요한 이미지는 자기 기기에서
뽑아 쓰세요.

## 2. 준비물

* [platform-tools](https://developer.android.com/tools/releases/platform-tools) (`adb`, `fastboot`)
* Python 3 + `pip install pycryptodome` (이 저장소의 빌드 스크립트용)
* 파티션 백업용(선택): [mtkclient](https://github.com/bkerler/mtkclient)(별도 가상환경에 설치), Windows는
  [UsbDk](https://github.com/daynix/UsbDk)도 필요
* GSI: [Doze-off/EvoX_treble 릴리스](https://github.com/Doze-off/EvoX_treble/releases)에서 **arm64, GApps 포함** 파일
  (시험: Evolution X 12.4, Android 17, 태그 `2026-12-01`). Android 16 빌드도 이 vendor와 맞습니다.
* [Magisk](https://github.com/topjohnwu/Magisk/releases) (시험: v31.1)

### Windows USB 문제와 해결
| 모드 | USB ID | 증상 | 해결 |
|---|---|---|---|
| Android(adb) | `0E8D:201C` | Windows는 인식하는데 `adb devices`가 비어 있음 | `$env:ADB_LIBUSB='1'; adb kill-server; adb start-server`. adb가 자꾸 끊기면 USB 선택적 절전 끄기 |
| 부트로더(fastboot) | `0E8D:201C` | libusb/WinUSB 드라이버(Zadig·libwdi 등이 설치)가 잡혀 있으면 `fastboot devices`가 비어 있음 | 관리자 PowerShell에서 아래 실행 후 USB 재연결: `Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Enum\USB\VID_0E8D&PID_201C\<instance>\Device Parameters' -Name DeviceInterfaceGUIDs -Type MultiString -Value '{F72FE0D4-CBCB-407D-8814-9ED673D0DD6B}'`. 드라이버를 다시 설치하면 원래 값으로 돌아가므로 다시 적용. Google `android_winusb.inf`에는 이 ID가 없음 |
| fastbootd | `18D1:4EE0` | `fastboot reboot fastboot` 뒤 인식 안 됨 | Google USB 드라이버(`android_winusb.inf`) 설치 후 재연결 |
| BROM(mtkclient) | `0E8D:0003` | 기본 libusb에서 "Access denied", 긴 읽기 중 USB 입출력 오류 | mtkclient가 UsbDk로 자동 전환됨. 허브 없이 본체 뒷면 USB 2.0 포트 사용, 큰 파티션은 나눠 읽기(3장) |
| Preloader | `0E8D:2000` | 드라이버 없음, mtkclient 사용 불가 | BROM 사용 |

## 3. 백업 (권장)

언락 전에 최소한 기기별 고유 파티션은 mtkclient로 받아 두세요. IMEI와 보정값이 들어 있어서 다른 기기 것으로 대신할 수
없습니다.

BROM 진입: mtkclient 명령을 먼저 실행해 둔 뒤, 기기 **전원을 끈 상태**에서 **볼륨 위 + 볼륨 아래**를 누른 채 USB를 연결합니다.
BROM에서는 화면이 꺼진 채로 있습니다.

```powershell
python mtk.py printgpt
python mtk.py r nvram,nvdata,nvcfg,protect1,protect2,proinfo,persist,seccfg nvram.bin,nvdata.bin,nvcfg.bin,protect1.bin,protect2.bin,proinfo.bin,persist.bin,seccfg.bin
python mtk.py r vbmeta_a,vbmeta_system_a,vbmeta_vendor_a,init_boot_a,boot_a,vendor_boot_a vbmeta_a.bin,vbmeta_system_a.bin,vbmeta_vendor_a.bin,init_boot_a.bin,boot_a.bin,vendor_boot_a.bin
```
`super`는 9GB(`0x240000000`)입니다. 연결이 끊기면 256MB씩 나눠 읽어 이어 붙이세요.
```powershell
python mtk.py ro super 0x0 0x10000000 super.part00      # 다음은 0x10000000, 0x20000000 ... 총 36조각
```
합친 파일 크기가 GPT의 super 크기와 같은지, 오프셋 `0x1000`에 LP 메타데이터 매직 `67446c61`이 있는지 확인하세요.
모든 파일의 SHA-256을 기록하세요. **NX1은 한 대만 연결하세요.** BROM은 시리얼을 알려 주지 않아서, 다른 기기를 덤프하는
실수를 해시로만 잡을 수 있습니다.

## 4. 부트로더 언락

1. 설정 → 휴대전화 정보 → *빌드번호* 7번 탭 → 개발자 옵션 → **OEM 잠금 해제**, **USB 디버깅** 켜기.
   확인: `adb shell getprop sys.oem_unlock_allowed` → `1`
2. 앱과 데이터를 백업하세요(언락하면 지워집니다). 루트가 없으면 APK만 받을 수 있습니다(`pm path <패키지>`). 데이터는 각
   앱의 내보내기 기능을 쓰세요(OTP, VPN 설정 등).
3. ```powershell
   adb reboot bootloader
   fastboot devices                 # Windows에서 비어 있으면 2장 참고
   fastboot flashing unlock         # 기기에서 볼륨 위로 확인
   fastboot getvar unlocked         # yes
   ```

## 5. GSI 설치

```powershell
fastboot getvar current-slot                                   # a
fastboot --disable-verity --disable-verification flash vbmeta_a vbmeta_a.bin
fastboot --disable-verity --disable-verification flash vbmeta_system_a vbmeta_system_a.bin
fastboot reboot fastboot                                       # fastbootd. 필요하면 재연결(2장)
fastboot getvar is-userspace                                   # yes
fastboot getvar snapshot-update-status                         # none
fastboot delete-logical-partition product_a                    # system_a는 785MB, GSI는 약 4GB
fastboot erase system_a
fastboot flash system_a system.img                             # 16조각 sparse 전송, 약 2분 30초
fastboot -w                                                    # "raw"/"cache" 경고는 무시해도 됨
fastboot reboot
```
* `vbmeta` 이미지는 **자기 기기 것**(3장)을 쓰세요. 한 대는 다른 변형 기기의 `vbmeta_a`로 플래시했는데, 검증을 끈 상태라
  부팅은 됐습니다. 그래도 자기 기기 것이 맞습니다. Google의 빈 `vbmeta.img`도 됩니다.
* `boot`, `init_boot`, `vendor_boot`, `vbmeta_vendor`, 모뎀, `nv*` 파티션은 건드리지 마세요.
* 부트로더를 **다시 잠그지 마세요.**
* 플래시 중 "fetch super unknown command"는 무시해도 됩니다.

결과: Evolution X 17.0 v12.4, Android 17. EvoX는 언락 상태인데도 순정 fingerprint, `locked`, `green`으로 보고합니다.

## 6. Magisk 루팅

1. **자기 기기**의 순정 `init_boot_a`를 준비합니다(3장 백업, 또는 BROM에서 `python mtk.py r init_boot_a init_boot_a.img`).
   SHA-256을 확인하세요. 다른 기기 것이나 이미 패치한 이미지는 안 됩니다.
2. `init_boot_a.img`와 `Magisk-v31.1.apk`를 기기로 복사하고, Magisk 설치 → *설치 → 파일 선택 및 패치*.
3. ```powershell
   adb pull /sdcard/Download/magisk_patched-XXXX.img
   adb reboot bootloader
   fastboot flash init_boot_a magisk_patched-XXXX.img
   fastboot reboot
   ```
4. Magisk를 한 번 열고(추가 재부팅함) Shell에 슈퍼유저 권한을 주세요. `su`는 `/debug_ramdisk/su`에 있습니다.

### 이 GSI의 adb shell 문제
* `pm`, `am`, `wm`, `settings`, `cmd`가 `Failed transaction (2147483646)`으로 실패하고 logcat에 `translate fd failed`가
  나옵니다. binder가 adb의 입출력을 넘기지 못하는 문제라, 파일로 돌려서 실행합니다:
  `cmd overlay list </dev/null >/data/local/tmp/o.txt 2>&1; cat /data/local/tmp/o.txt`
* `adb root` 뒤에는 같은 명령이 다른 이유로 실패합니다(adbd가 `u:r:su:s0`로 돌아 SELinux가 막음). `adb unroot` 후
  `/debug_ramdisk/su -c`를 쓰세요.

## 7. UI 수정

[README.md](README.md)대로 Magisk 모듈을 빌드해 설치하세요. 펀치홀 컷아웃, 상태바·알림창 헤더, 런처 4×5 그리드,
Private Compute Services 충돌, surfaceflinger 로그 폭주, Pixel Weather, 배터리 조정이 들어 있습니다.

## 8. LG U+ 통화(VoLTE)

순정 MediaTek IMS 앱(`com.mediatek.ims`), 전화 서비스(`MtkTeleService`), MediaTek 통신 프레임워크는
`system`/`system_ext`에 있어서 GSI로 바뀝니다. vendor 쪽 IMS 데몬은 그대로 남습니다.

* 설정 → Treble 설정 → IMS features: MediaTek IMS APK 설치, *Request IMS network* 켜기. *Force 4G calling*은 처음엔 끄세요.
  IMS 앱 배터리 사용을 제한 없음으로 하고 재부팅.
* 순정 APN(모두 MCC 450 / MNC 06, IPv4/IPv6, MVNO 항목 없음, 알뜰폰 유심도 그대로 사용). 없으면 추가하세요:

| 이름 | APN | 유형 | 비고 |
|---|---|---|---|
| LGU | internet.lguplus.co.kr | default,supl | |
| LGU IMS | ims | ims,mms | MMSC `http://omammsc.uplus.co.kr:9084` |
| LGU Tethering | tethering.lguplus.co.kr | dun | 로밍 프로토콜 IP |
| LGU Emergency | emergency.lguplus.co.kr | emergency | 화면에 안 보임 |
| LGU IA | (빈 값) | ia | 화면에 안 보임 |

* LG U+는 3G 음성망과 CDMA가 없어서, 통화가 되면 VoLTE가 동작하는 것입니다.
* 발신은 되는데 수신이 부재중으로 빠지면 IMS APN의 `profile_id`를 2로 설정하세요
  ([TrebleDroid 이슈 #200](https://github.com/TrebleDroid/treble_experimentations/issues/200)).
* SIM 2 VoLTE는 안 될 수 있습니다. 순정은 MediaTek 듀얼 IMS(`persist.vendor.mims_support=2`)를 쓰는데 GSI에는 없습니다.

## 9. 알려진 한계

| 항목 | 상태 |
|---|---|
| Play Integrity | **BASIC 통과**: GSI 롬 자체의 Play Integrity 기능(EvoX 설정)을 켜면 됨. **DEVICE·STRONG 실패**: TEE(TrustKernel KeyMint)에 인증 키가 없고(`ensure_keybox failed`, -74) 원격 키 발급도 거부함. 모듈(PlayIntegrityFork, TrickyStore)은 통하지 않음. 자세한 내용은 README §5.8 |
| 사라지는 순정 앱 | MediaTek 카메라(GSI 카메라는 vendor HAL로 동작), FM, 엔지니어 모드, 예약 전원 켜기·끄기, IR 리모컨 앱, MiraVision, DuraSpeed |
| GPS | MediaTek LPPe 등 측위 보조 서비스가 빠져서 첫 측위가 느릴 수 있음 |
| 배터리 | 문제 없음: 화면 끔 시간당 0.55%, 대기 시간의 83%를 깊은 Doze (README §5.7) |
| DSU | 이 펌웨어에서는 사용 불가. GSI는 직접 플래시해서 시험 |

## 10. 순정으로 되돌리기

부트로더 모드에서 3장의 자기 기기 백업을 플래시합니다:
```powershell
fastboot flash vbmeta_a vbmeta_a.bin
fastboot flash vbmeta_system_a vbmeta_system_a.bin
fastboot flash init_boot_a init_boot_a.bin
fastboot flash super super_full.img
fastboot -w
```
`super` 백업이 없으면 자기 기기 변형에 맞는 순정 펌웨어를 제조사에서 받아야 합니다.
