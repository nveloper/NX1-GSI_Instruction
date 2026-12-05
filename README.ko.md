# BlueFox NX1 GSI 설치 가이드

[English](README.md) | **한국어**

**BlueFox NX1**에 GSI(Generic System Image)를 올리는 방법과, 그 과정에서 확인한 내용을 정리한 저장소다.
2026년 12월, 실제 기기 두 대(미국판 `B1USA`, 유럽판 `EEA`)에서 직접 진행하고 검증했다.

NX1은 커스텀 롬도 없고 순정 펌웨어도 공개되어 있지 않다.
잠긴 순정 상태에서 루팅된 Evolution X GSI를 일상용으로 쓰기까지의 전 과정을 기록했다.
같은 기기를 가진 사람이면 그대로 따라 할 수 있다.

## 문서

| 문서 | 내용 |
|---|---|
| [설치 가이드](INSTALL.ko.md) | 부트로더 언락 → 백업 → GSI 설치 → Magisk 루팅 → LG U+ VoLTE |
| [UI 수정 가이드](UI_FIXES.ko.md) | 이 화면에서 생기는 GSI UI 문제 수정용 Magisk 모듈 (펀치홀, 상태바, 런처 그리드 등)<br>배터리 분석, Play Integrity 조사 결과 |

설치 가이드부터 진행한 뒤 UI 수정을 적용한다.

## 기기

| 항목 | 값 |
|---|---|
| SoC | MediaTek MT6768 (Helio G85 계열) |
| 순정 OS | Android 15, vendor API `202404`, VNDK 없음 |
| Treble | 지원 (arm64, A/B, Virtual A/B) |
| 화면 | 540×1168, 밀도 269, 알약형 펀치홀 |
| 펌웨어 변형 | `BF001`(B1USA), `BF001_EEA`<br>서로 이미지 호환 안 됨 |

## 결과

- 테스트 GSI: [Evolution X 12.4 (Android 17)](https://github.com/Doze-off/EvoX_treble/releases), arm64 GApps
- 루팅: Magisk v31.1

| 항목 | 상태 |
|---|---|
| 부팅, 화면, 터치, Wi-Fi, 카메라 | 정상 |
| 통화 / VoLTE (LG U+) | 설정 방법 정리 (Treble IMS 설정, APN)<br>GSI에서의 동작 여부는 아직 미확인<br>SIM 2 VoLTE는 안 될 수 있음 |
| 배터리 | 순정 수준<br>화면 꺼짐 시 시간당 0.55%, deep Doze 83% |
| UI | 수정 모듈 필요 (펀치홀, 알림창 헤더, 런처 4×5 그리드) |
| Play Integrity | BASIC: 롬 내장 기능으로 통과<br>DEVICE·STRONG: 실패 (TEE에 증명 키 없음) |
| 빠지는 순정 앱 | MediaTek 카메라, FM, 엔지니어 모드, 예약 전원, IR 리모컨, MiraVision, DuraSpeed |
| DSU | 사용 불가, GSI는 직접 플래시 |

## 저장소 파일

| 파일 | 용도 |
|---|---|
| `build_all.ps1` | 오버레이 APK와 Magisk 모듈 zip 빌드 |
| `build_rro.py`, `sign_v2.py` | 순수 Python RRO APK 빌더, APK Signature Scheme v2 서명 |
| `make_module.ps1` | UI 오버레이 Magisk 모듈 패키징 |
| `patch_launcher_grid.py`, `make_launcher_module.ps1` | Pixel Launcher 4×5 그리드 패치 및 모듈 패키징 |
| `dimens.py`, `axml_dump.py` | APK 리소스 이름 조회 |
| `apkcert.py` | APK 서명 인증서 출력 (다운로드 파일 검증용) |

서명 키, APK, 펌웨어 이미지, Google 바이너리는 포함하지 않는다.
각자 자기 기기에서 추출해 빌드한다.

## 주의

- 언락하면 기기가 초기화된다.
- 직접 만든 백업 없이는 순정으로 돌아갈 방법이 없다.
- 모든 작업의 책임은 본인에게 있다.
