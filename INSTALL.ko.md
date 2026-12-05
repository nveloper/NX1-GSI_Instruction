# BlueFox NX1 GSI 설치 가이드

[English](INSTALL.md) | **한국어**

부트로더 언락 → EvoX GSI 설치 → Magisk 루팅까지의 과정 정리.
2026년 12월, NX1 두 대(미국판 `B1USA`, 유럽판 `EEA`)로 직접 진행함.
설치가 끝났으면 [UI 수정 가이드](README.ko.md)로 넘어가면 됨.

> ⚠️ **시작 전에 꼭 확인**
> - 언락하면 **데이터 전부 초기화**됨
> - NX1은 **순정 펌웨어가 공개돼 있지 않음** (제조사에 따로 요청해야 함). `super`를 덮어쓰고 나면 직접 떠 둔 백업 말고는 복구 수단이 없음
> - **Play Integrity**: BASIC은 롬 내장 기능으로 통과 가능. DEVICE·STRONG은 불가 → 이걸 요구하는 앱은 못 씀 (9번 항목)
> - Windows 기준으로 작성. Linux도 똑같이 되고, Windows 드라이버 내용만 건너뛰면 됨

---

## 1. 기기 사양

| 항목 | 내용 |
|---|---|
| SoC | MT6768 (Helio G85 계열, BROM HW code `0x707`) |
| 순정 OS | Android 15 (`AP3A.240905.015.A2`), vendor API `202404`, VNDK 없음 |
| Treble | 지원 (arm64) |
| 파티션 | A/B (순정은 `_a` 슬롯), 동적 파티션, 압축 Virtual A/B |
| vbmeta | `vbmeta`, `vbmeta_system`, `vbmeta_vendor` (전부 A/B) |
| 부트 | `boot`, `init_boot` (Magisk는 여기에 패치), `vendor_boot` (recovery 포함) |
| 화면 | 540×1168, 밀도 269, 알약형 펀치홀 |
| 배터리 | 전력 프로파일 기준 3178mAh |

펌웨어는 `BF001`(B1USA)와 `BF001_EEA` 두 종류를 확인함. **서로 이미지 호환 안 됨.** 이미지는 반드시 본인 기기에서 뽑아서 쓸 것.

## 2. 준비물

- [platform-tools](https://developer.android.com/tools/releases/platform-tools) (`adb`, `fastboot`)
- Python 3 + `pip install pycryptodome` (이 저장소 빌드 스크립트용)
- 백업할 거면: [mtkclient](https://github.com/bkerler/mtkclient) (가상환경 따로 만들어서 설치 권장), Windows는 [UsbDk](https://github.com/daynix/UsbDk)도 필요
- GSI: [Doze-off/EvoX_treble](https://github.com/Doze-off/EvoX_treble/releases)에서 **arm64 + GApps 포함** 파일
  - 테스트 버전: Evolution X 12.4 (Android 17, `2026-12-01` 태그)
  - Android 16 빌드도 이 vendor랑 맞음
- [Magisk](https://github.com/topjohnwu/Magisk/releases) (v31.1로 테스트)

### Windows에서 기기가 안 잡힐 때

| 모드 | USB ID | 증상 | 해결 |
|---|---|---|---|
| 일반(adb) | `0E8D:201C` | 장치 관리자엔 보이는데 `adb devices`가 비어 있음 | `$env:ADB_LIBUSB='1'; adb kill-server; adb start-server`<br>자꾸 끊기면 USB 선택적 절전 끄기 |
| 부트로더(fastboot) | `0E8D:201C` | Zadig 등으로 WinUSB 드라이버를 깔아 둔 상태면 `fastboot devices`가 비어 있음 | 관리자 PowerShell에서 아래 명령 실행 후 케이블 다시 꽂기 (아래 참고) |
| fastbootd | `18D1:4EE0` | `fastboot reboot fastboot` 이후 인식 안 됨 | Google USB 드라이버(`android_winusb.inf`) 설치 후 다시 꽂기 |
| BROM | `0E8D:0003` | mtkclient가 "Access denied", 큰 파티션 읽다가 USB 오류로 끊김 | 알아서 UsbDk로 넘어감. 허브 빼고 본체 뒤쪽 USB 2.0 포트에 직결. 큰 파티션은 나눠서 읽기 (3번 항목) |
| Preloader | `0E8D:2000` | 드라이버가 없어서 mtkclient로 못 씀 | BROM으로 들어가면 됨 |

부트로더 모드 인식 문제 해결 명령:
```powershell
Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Enum\USB\VID_0E8D&PID_201C\<instance>\Device Parameters' -Name DeviceInterfaceGUIDs -Type MultiString -Value '{F72FE0D4-CBCB-407D-8814-9ED673D0DD6B}'
```
- 드라이버를 다시 깔면 값이 원래대로 돌아가니 그때마다 다시 적용
- Google 드라이버(`android_winusb.inf`)에는 이 ID가 없어서 설치가 안 됨. 그래서 이 방법을 씀

## 3. 백업 (권장)

언락 전에 최소한 기기 고유 파티션은 떠 두는 걸 추천. IMEI랑 보정값이 들어 있어서 다른 기기 걸로는 대체가 안 됨.

**BROM 진입 방법**: mtkclient 명령부터 실행해 놓고 → 폰 **전원 끈 상태**에서 **볼륨 업 + 볼륨 다운** 누른 채로 USB 연결. BROM 모드는 화면이 꺼진 채로 유지됨.

```powershell
python mtk.py printgpt
python mtk.py r nvram,nvdata,nvcfg,protect1,protect2,proinfo,persist,seccfg nvram.bin,nvdata.bin,nvcfg.bin,protect1.bin,protect2.bin,proinfo.bin,persist.bin,seccfg.bin
python mtk.py r vbmeta_a,vbmeta_system_a,vbmeta_vendor_a,init_boot_a,boot_a,vendor_boot_a vbmeta_a.bin,vbmeta_system_a.bin,vbmeta_vendor_a.bin,init_boot_a.bin,boot_a.bin,vendor_boot_a.bin
```

`super`는 9GB(`0x240000000`)라 중간에 끊기기 쉬움. 256MB씩 나눠 읽고 나중에 합치면 됨.
```powershell
python mtk.py ro super 0x0 0x10000000 super.part00      # 다음 조각은 0x10000000, 0x20000000 ... 총 36개
```
- 합친 파일 크기가 GPT상 super 크기랑 같은지 확인
- 오프셋 `0x1000`에 LP 메타데이터 매직(`67446c61`)이 있으면 정상
- 파일마다 SHA-256 기록해 둘 것
- **NX1은 한 대만 연결할 것.** BROM은 시리얼을 안 알려 줘서, 엉뚱한 기기를 떴는지는 해시로만 알 수 있음

## 4. 부트로더 언락

1. 설정 → 휴대전화 정보 → *빌드번호* 7번 탭 → 개발자 옵션에서 **OEM 잠금 해제**, **USB 디버깅** 켜기
   - 확인: `adb shell getprop sys.oem_unlock_allowed` → `1`
2. 앱·데이터 백업 (언락하면 다 날아감)
   - 루트 없이는 APK만 뽑을 수 있음 (`pm path <패키지명>`)
   - 데이터는 앱 자체 내보내기 기능 사용 (OTP, VPN 설정 등)
3. 언락
   ```powershell
   adb reboot bootloader
   fastboot devices                 # Windows에서 안 보이면 2번 항목 참고
   fastboot flashing unlock         # 폰에서 볼륨 업으로 확인
   fastboot getvar unlocked         # yes 나오면 성공
   ```

## 5. GSI 설치

```powershell
fastboot getvar current-slot                                   # a
fastboot --disable-verity --disable-verification flash vbmeta_a vbmeta_a.bin
fastboot --disable-verity --disable-verification flash vbmeta_system_a vbmeta_system_a.bin
fastboot reboot fastboot                                       # fastbootd 진입, 안 잡히면 다시 꽂기
fastboot getvar is-userspace                                   # yes
fastboot getvar snapshot-update-status                         # none
fastboot delete-logical-partition product_a                    # system_a가 785MB뿐이라 공간 확보용
fastboot erase system_a
fastboot flash system_a system.img                             # sparse 16조각 전송, 2분 반 정도
fastboot -w                                                    # raw/cache 관련 경고는 무시
fastboot reboot
```

참고 사항
- `vbmeta`는 **본인 기기 백업본**(3번 항목) 사용 권장
  - 실제로 한 대는 다른 변형 기기의 `vbmeta_a`로 플래시했는데 검증을 꺼 둔 상태라 부팅은 됐음. 그래도 본인 것 쓰는 게 깔끔함
  - Google에서 배포하는 빈 `vbmeta.img`로도 가능
- `boot`, `init_boot`, `vendor_boot`, `vbmeta_vendor`, 모뎀, `nv*` 파티션은 건드리지 말 것
- 부트로더 **다시 잠그면 안 됨**
- 플래시 중에 뜨는 "fetch super unknown command"는 무시해도 됨

설치 결과: Evolution X 17.0 v12.4 (Android 17). 언락 상태지만 EvoX가 fingerprint를 순정값으로, 부트 상태를 `locked`/`green`으로 표시해 줌.

## 6. Magisk 루팅

1. **본인 기기**의 순정 `init_boot_a` 준비
   - 3번에서 백업했으면 그거 쓰고, 아니면 BROM에서 `python mtk.py r init_boot_a init_boot_a.img`
   - SHA-256 꼭 확인. 다른 기기 거나 이미 패치된 이미지면 안 됨
2. `init_boot_a.img`, `Magisk-v31.1.apk`를 폰에 복사 → Magisk 설치 → *설치 → 파일 선택 및 패치*
3. 패치된 이미지 플래시
   ```powershell
   adb pull /sdcard/Download/magisk_patched-XXXX.img
   adb reboot bootloader
   fastboot flash init_boot_a magisk_patched-XXXX.img
   fastboot reboot
   ```
4. Magisk 한 번 실행 (추가 재부팅 진행됨) → Shell에 슈퍼유저 권한 허용. `su` 경로는 `/debug_ramdisk/su`

### 이 GSI에서 adb shell 명령이 실패할 때

- **`pm`, `am`, `wm`, `settings`, `cmd`가 `Failed transaction (2147483646)`으로 실패**
  - logcat에 `translate fd failed`가 찍힘. binder가 adb 입출력을 못 넘겨서 생기는 문제
  - 입출력을 파일로 돌리면 해결:
    ```sh
    cmd overlay list </dev/null >/data/local/tmp/o.txt 2>&1; cat /data/local/tmp/o.txt
    ```
- **`adb root` 이후에 같은 명령이 실패**
  - 원인이 다름. adbd가 `u:r:su:s0`로 돌아서 SELinux가 막는 것
  - `adb unroot` 하고 `/debug_ramdisk/su -c`로 실행

## 7. UI 수정

[UI 수정 가이드](README.ko.md) 참고해서 Magisk 모듈 빌드·설치.
펀치홀 컷아웃, 상태바·알림창 헤더, 런처 4×5 그리드, Private Compute Services 오류, surfaceflinger 로그 폭주, Pixel Weather, 배터리 설정까지 포함.

## 8. LG U+ 통화 (VoLTE)

순정 MediaTek IMS 앱(`com.mediatek.ims`), 전화 서비스(`MtkTeleService`), MediaTek 통신 프레임워크가 `system`/`system_ext`에 있어서 GSI 설치하면 다 교체됨. vendor 쪽 IMS 데몬은 그대로 남음.

설정 방법
- 설정 → Treble 설정 → IMS features
  - MediaTek IMS APK 설치
  - *Request IMS network* 켜기
  - *Force 4G calling*은 일단 끄고 시작
- IMS 앱 배터리 사용 '제한 없음'으로 바꾸고 재부팅

순정 APN (전부 MCC 450 / MNC 06, IPv4/IPv6, MVNO 항목 없음. 알뜰폰 유심도 이거 그대로 씀). 없으면 직접 추가:

| 이름 | APN | 유형 | 비고 |
|---|---|---|---|
| LGU | internet.lguplus.co.kr | default,supl | |
| LGU IMS | ims | ims,mms | MMSC `http://omammsc.uplus.co.kr:9084` |
| LGU Tethering | tethering.lguplus.co.kr | dun | 로밍 프로토콜 IP |
| LGU Emergency | emergency.lguplus.co.kr | emergency | 설정 화면엔 안 보임 |
| LGU IA | (비워 둠) | ia | 설정 화면엔 안 보임 |

알아 둘 것
- LG U+는 3G 음성망도 CDMA도 없음 → **전화가 되면 VoLTE가 되는 것**
- 발신은 되는데 수신이 부재중으로 빠지면: IMS APN의 `profile_id`를 2로 ([TrebleDroid #200](https://github.com/TrebleDroid/treble_experimentations/issues/200))
- SIM 2 VoLTE는 안 될 수 있음. 순정은 MediaTek 듀얼 IMS(`persist.vendor.mims_support=2`)를 쓰는데 GSI엔 이게 없음

## 9. 알려진 문제

| 항목 | 상태 |
|---|---|
| Play Integrity | **BASIC 통과** → 롬 자체의 Play Integrity 기능(EvoX 설정)을 켜면 됨<br>**DEVICE·STRONG 불가** → TEE(TrustKernel KeyMint)에 인증 키가 없음(`ensure_keybox failed`, -74). 원격 키 발급도 TEE가 거부함<br>모듈(PlayIntegrityFork, TrickyStore)은 효과 없음. 자세한 건 [README §5.8](README.ko.md#58-루팅-숨기기와-play-integrity) |
| 빠지는 순정 앱 | MediaTek 카메라 (GSI 카메라는 vendor HAL로 정상 동작), FM, 엔지니어 모드, 예약 전원 켜기/끄기, IR 리모컨 앱, MiraVision, DuraSpeed |
| GPS | MediaTek LPPe 등 측위 보조 서비스가 빠져서 첫 측위가 느릴 수 있음 |
| 배터리 | 문제없음. 화면 끈 상태 시간당 0.55%, 대기 시간의 83%를 deep Doze로 보냄 ([README §5.7](README.ko.md#57-배터리-분석과-선택-설정)) |
| DSU | 이 펌웨어에선 안 됨. GSI 테스트하려면 직접 플래시해야 함 |

## 10. 순정 복구

부트로더 모드에서 3번 항목에서 뜬 백업을 플래시:
```powershell
fastboot flash vbmeta_a vbmeta_a.bin
fastboot flash vbmeta_system_a vbmeta_system_a.bin
fastboot flash init_boot_a init_boot_a.bin
fastboot flash super super_full.img
fastboot -w
```
`super` 백업이 없으면 본인 기기 변형에 맞는 순정 펌웨어를 제조사에서 받아야 함.
