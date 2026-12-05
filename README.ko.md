# BlueFox NX1 GSI 설치 가이드

[English](README.md) | **한국어**

BlueFox NX1에 GSI(Generic System Image)를 올리는 방법과 그 과정에서 확인한 내용을 정리한 저장소입니다.
2026년 12월, 미국판(`B1USA`)과 유럽판(`EEA`) 두 대에서 직접 진행하면서 검증한 내용만 담았습니다.

## 문서

| 문서 | 내용 |
|---|---|
| [설치 가이드](INSTALL.ko.md) | 부트로더 언락, 백업, GSI 설치, Magisk 루팅 |
| [UI 수정 가이드](UI_FIXES.ko.md) | GSI UI 문제 수정용 Magisk 모듈 (펀치홀, 상태바, 런처 그리드 등)<br>배터리 분석, Play Integrity 조사 결과 |

설치 가이드를 먼저 진행한 다음 UI 수정 가이드를 적용하면 됩니다.

## 기기 정보

| 항목 | 값 |
|---|---|
| SoC | MediaTek MT6768 (Helio G85 계열) |
| 순정 OS | Android 15, vendor API `202404`, VNDK 없음 |
| Treble | 지원 (arm64, A/B, Virtual A/B) |
| 화면 | 540×1168, 밀도 269, 알약형 펀치홀 |
| 펌웨어 변형 | `BF001`(B1USA), `BF001_EEA`<br>변형 간 이미지 호환 안 됨 |

## 테스트 결과

[Evolution X 12.4 (Android 17)](https://github.com/Doze-off/EvoX_treble/releases) arm64 GApps 빌드에 Magisk v31.1로 루팅한 상태 기준입니다.

| 항목 | 상태 |
|---|---|
| 부팅, 화면, 터치, Wi-Fi, 블루투스, 카메라 | 정상 |
| 배터리 | 순정과 비슷한 수준<br>화면 꺼짐 시 시간당 0.55%, deep Doze 83% |
| UI | 수정 모듈 적용 필요 (펀치홀, 알림창 헤더, 런처 4×5 그리드) |
| Play Integrity | BASIC: 롬 내장 기능으로 통과<br>DEVICE·STRONG: 실패 (TEE에 증명 키 없음) |
| VoLTE | 미적용 (IMS 패치 안 함) |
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
| `apkcert.py` | APK 서명 인증서 확인 (다운로드한 파일 검증용) |

서명 키, APK, 펌웨어 이미지, Google 바이너리는 올려 두지 않았습니다. 각자 기기에서 추출해서 빌드하시면 됩니다.

## 주의

언락하면 기기가 초기화되고, 백업이 없으면 순정으로 되돌리기 어렵습니다.
모든 작업은 본인 책임하에 진행해 주세요.
