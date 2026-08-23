# Onion Test Unreal Engine 5.8 프로젝트 설정

- 작성일: 2026-08-23
- 대상 프로젝트: Onion Test
- Unreal Engine: 5.8
- 프로젝트 유형: Blueprint 기반 모바일 Handheld AR
- 프로젝트 파일: `C:\Discovery\Cosmo\dev\maam-mini-game\oniontest\oniontest\oniontest.uproject`

## 1. 설정 목표

Onion Test는 모바일 AR 환경에서 ONN-C 캐릭터와 MND-N 대화 UI를 시험하는 프로젝트다. 초기 단계에서는 고사양 데스크톱 그래픽보다 다음 항목을 우선한다.

1. Android 및 iOS 모바일 기기에서의 실행 안정성
2. AR 카메라와 캐릭터 표시 성능
3. UMG 대화 UI와 ONN-C HTTP API 연동
4. Unreal MCP를 통한 에디터 작업 보조
5. 낮은 렌더링 비용과 빠른 반복 테스트

## 2. 확인된 기본 설정

현재 프로젝트에는 다음 항목이 설정되어 있다.

| 항목 | 설정값 |
| --- | --- |
| 엔진 연결 버전(Engine Association) | 5.8 |
| 시작 맵(Editor Startup Map) | `HandheldARBlankMap` |
| 기본 게임 맵(Game Default Map) | `HandheldARBlankMap` |
| 기본 게임 모드(Default Game Mode) | `BP_ARGameMode` |
| AR로 시작(Start in AR) | 활성화 |
| AR 지원(Support AR) | 활성화 |
| 대상 플랫폼(Target Platforms) | Android, iOS |
| 입력 체계(Input System) | Enhanced Input |

## 3. SM6 및 가상 섀도 맵 경고

### 발생한 메시지

가상 섀도 맵 레이 트레이싱(Virtual Shadow Map Ray Tracing)을 사용하려면 Shader Model 6(SM6)이 필요하다는 경고가 표시됐다.

### 판단

이 경고를 없애기 위해 SM6를 활성화하지 않는다. SM6, 레이 트레이싱과 가상 섀도 맵은 고사양 데스크톱 렌더링에 적합하지만, Onion Test의 초기 모바일 AR 검증에는 비용이 크다.

따라서 SM6를 추가하는 대신 해당 고비용 렌더링 기능을 비활성화한다.

### 적용할 설정

경로: **프로젝트 세팅(Project Settings) > 엔진(Engine) > 렌더링(Rendering)**

| 설정 | 권장값 |
| --- | --- |
| 섀도 맵 방식(Shadow Map Method) | Shadow Maps |
| 하드웨어 레이 트레이싱 지원(Support Hardware Ray Tracing) | 끄기 |
| 동적 전역 조명 방식(Dynamic Global Illumination Method) | 없음(None) |
| 반사 방식(Reflection Method) | 없음(None) |
| 메시 거리장 생성(Generate Mesh Distance Fields) | 끄기 |
| 서브스트레이트(Substrate) | 끄기 |
| 모션 블러(Motion Blur) | 끄기 |
| 모바일 HDR(Mobile HDR) | 초기에는 끄기 |
| 모바일 안티앨리어싱(Mobile Anti-Aliasing) | MSAA 2x부터 시험 |

설정을 변경한 뒤 Unreal Editor를 완전히 종료하고 다시 실행한다. 프로젝트의 시각 품질이 부족할 경우 모든 기능을 한꺼번에 켜지 않고 실제 모바일 기기에서 한 항목씩 다시 평가한다.

## 4. 대상 하드웨어 설정

경로: **프로젝트 세팅(Project Settings) > 대상 하드웨어(Target Hardware)**

| 설정 | 권장값 |
| --- | --- |
| 대상 하드웨어(Target Hardware) | 모바일/태블릿(Mobile/Tablet) |
| 그래픽 프리셋(Quality Preset) | 확장 가능(Scalable) |

이 설정은 모바일에서 지원되지 않거나 비용이 큰 데스크톱 렌더링 기능을 줄이는 기준값으로 사용한다.

## 5. Android 초기 설정

경로: **프로젝트 세팅(Project Settings) > 플랫폼(Platforms) > Android**

1. APK 패키징의 **지금 구성(Configure Now)**을 실행한다.
2. Android SDK 라이선스가 표시되면 승인한다.
3. 패키지 이름은 역도메인 형식으로 지정한다. 예: `com.cosmo.oniontest`.
4. 개발 초기에는 ARM64를 기본 대상으로 사용한다.
5. 실제 배포 전에는 당시 Google Play의 Target SDK 요구사항을 다시 확인한다.

모바일 기기에서 PC의 ONN-C API를 호출할 때 `127.0.0.1`은 PC가 아니라 모바일 기기 자신을 뜻한다. 따라서 동일 네트워크에 있는 PC의 LAN 주소를 별도의 개발 설정으로 사용해야 한다. 운영 환경에서는 HTTPS, 인증과 서버 주소 분리를 추가한다.

## 6. Unreal MCP 설정

Unreal MCP는 Onion Test 게임 안에서 모델 응답을 생성하는 기능이 아니다. Codex 같은 MCP 클라이언트가 Unreal Editor의 액터, 에셋, 조명, UMG와 자동화 기능을 조작하도록 돕는 개발 도구다. 게임 실행 중 ONN-C와 대화하는 기능은 기존 HTTP API 연결이 담당한다.

### 플러그인 활성화

경로: **편집(Edit) > 플러그인(Plugins)**

1. 실험적 플러그인 표시(Show Experimental Plugins)를 활성화한다.
2. `Unreal MCP`를 검색하고 활성화한다.
3. `All Toolsets`를 검색하고 활성화한다.
4. 에디터를 완전히 재시작한다.

플러그인 검색 이름은 `Model Context Protocol`이 아니라 `Unreal MCP`다.

### MCP 서버 설정

경로: **편집(Edit) > 에디터 개인 설정(Editor Preferences) > Model Context Protocol**

| 설정 | 권장값 |
| --- | --- |
| 자동 서버 시작(Auto Start Server) | 켜기 |
| 서버 포트(Server Port) | 8000 |
| URL 경로(URL Path) | `/mcp` |
| 도구 검색(Enable Tool Search) | 켜기 |

Codex 설정 생성 명령:

```text
ModelContextProtocol.GenerateClientConfig Codex
```

기본 로컬 MCP 주소:

```text
http://127.0.0.1:8000/mcp
```

MCP 서버는 기본적으로 로컬 개발용이다. 인증 없이 외부 네트워크에 공개하거나 모바일 원격 접속용 서버로 사용하지 않는다.

## 7. 적용 순서

1. 레이 트레이싱과 가상 섀도 맵을 비활성화한다.
2. 에디터를 재시작하고 SM6 경고가 사라졌는지 확인한다.
3. 모바일/태블릿 및 Scalable 프리셋을 확인한다.
4. 기존 `WBP_OnionChat` 위젯이 정상적으로 열리는지 확인한다.
5. Unreal MCP와 All Toolsets를 활성화하고 다시 시작한다.
6. MCP 서버를 시작한 뒤 Codex 연결을 확인한다.
7. 에디터 미리보기에서 UI를 확인한다.
8. Android 실기기에서 AR, UI와 API 주소를 검증한다.

## 8. 변경 원칙

- 렌더링 옵션은 실제 모바일 기기 측정 결과를 근거로 한 항목씩 변경한다.
- MCP 설정과 게임 런타임 AI 설정을 분리한다.
- ONN-C API 주소, 모델 API 키와 운영 비밀값은 프로젝트 문서나 Git에 기록하지 않는다.
- 변경 후에는 날짜, 기기, 프레임 속도, 발열, AR 추적 상태와 UI 문제를 연구 일지에 기록한다.

