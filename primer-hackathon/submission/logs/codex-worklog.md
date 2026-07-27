# Codex 작업 로그

## 2026-07-09

### 목표

카카오페이증권 사용자를 위한 FOMO Shield 플러그인을 해커톤 제출 규칙에 맞게 정리하고, 기존 메모앱과 별도의 보조 앱 구조로 확장한다.

### 구조 변경

- 기존 메모앱은 `src/prototype/kavest-note.html`에 그대로 보존했다.
- 기존 메모앱의 진입 UX를 `카카오페이 홈 하단 5탭 -> 증권 -> 증권 내부 하단 메뉴 -> 메모 -> 일일메모/기록보기/포모가드` 흐름으로 정리했다.
- FOMO Shield 보조 앱을 `src/prototype/fomo-shield-assistant.html`로 추가했다.
- 보조 앱은 사용자가 작성한 투자 메모를 입력받아 전문가 기준으로 다시 점검한다.
- Expert LightRAG 데모 구현을 `src/expert_lightrag/`에 추가했다.
- Decision Memory Graph는 현재 구현하지 않고, 향후 저장할 반복 패턴 태그만 출력한다.

### 핵심 흐름

```text
기존 메모앱
사용자 투자 메모 작성

↓

FOMO Shield 보조 앱
메모 선택 또는 입력

↓

Expert LightRAG
전문가 지식베이스 검색

↓

AI Reflection Output
FOMO 위험도, 감정 신호, 근거 문장, 투자 전 질문, 보류/재검토 안내

↓

Decision Memory Graph: future
반복 패턴 저장
```

### 추가한 전문가 점검 기준

- 급등 후 추격매수 체크
- 손실 만회 매수 체크
- 뉴스 기반 과열 체크
- 투자 원칙 위반 체크
- 보유 기간/손실 허용 범위 체크
- 군중 심리 체크

### 생성 및 정리한 파일

- `src/.codex-plugin/plugin.json`
- `src/skills/fomo-shield/SKILL.md`
- `src/.mcp.json`
- `src/examples/sample_input.json`
- `src/expert_lightrag/__init__.py`
- `src/expert_lightrag/advisor.py`
- `src/expert_lightrag/knowledge_base.json`
- `src/risk_engine/fomo_score.py`
- `src/prototype/kavest-note.html`
- `src/prototype/fomo-shield-assistant.html`
- `README.md`
- `logs/codex-worklog.md`

### 검증 계획

- JSON 파일 파싱 확인
- `python src/expert_lightrag/advisor.py` 실행 확인
- `python src/risk_engine/fomo_score.py` 실행 확인
- 제출 ZIP 최상위 구조 확인

### 남은 개선 사항

- 기존 메모앱과 보조 앱 간 실제 데이터 전달
- 사용자별 반복 패턴 저장소 구현
- Decision Memory Graph 시각화
- 실서비스 환경의 보안, 개인정보, 금융 규제 검토

## 2026-07-10

### Skill 및 MCP 통합

- 기존 단일 `fomo-shield` Skill을 고객용 `fomo-shield-investor`와 기업용 `fomo-shield-market-operator`로 분리했다.
- 하나의 `fomo-shield` 플러그인이 두 Skill과 하나의 stdio MCP 서버를 포함하도록 manifest를 갱신했다.
- 공개, 투자자, 운영자 역할을 서명 토큰으로 구분하고 MCP 서버가 도구 목록과 호출 권한을 모두 검사하도록 구현했다.
- 공개 시장 데이터, 개인 복기, 운영 감사 기록을 별도 저장소로 분리했다.
- 운영자가 개인 복기 원문을 조회할 수 있는 도구는 제공하지 않았다.
- 고객과 운영자가 `server/scoring/engine.py`의 동일한 점수 엔진을 사용하도록 통합했다.
- 모든 MCP 도구에 실제 동작과 일치하는 안전 힌트를 추가했다.

### 검증

- 고객 역할 테스트
- 운영자 역할 테스트
- 인증 토큰 검증 테스트
- MCP 초기화·도구 목록·structured content 테스트
- Skill 및 plugin manifest 검증
# 2026-07-10 - 4-Lens FOMO Radar

- 네 렌즈 상세 패널 클릭형 개인 메모 창과 `나의 기록` 탭 추가
- 정적 데모용 localStorage 기록·검색과 인증 사용자용 MCP 메모 저장소 분리
- `save_market_note`, `list_market_notes`, `search_market_notes` 도구 및 사용자 격리 테스트 추가
- 개인 메모 LightRAG 주입 경계와 결정론적 fallback 검색 추가, Decision Memory Graph는 제외
- 프로토타입을 왼쪽 MTS 호스트 예시와 오른쪽 독립 FOMO Shield 플러그인 구조로 분리
- MTS의 플러그인 호출 버튼과 반응형 세로 배치 추가
- KOSPI·KOSDAQ 75거래일 결정론적 시장 fixture와 데모 뉴스 추가
- 거래대금·개인 순매수·뉴스량 변화 분석, CUSUM 흐름 전환, 규칙 기반 시장 국면 모듈 분리
- 지수·산업·변동성·소식 렌즈와 고객용 요약·질문 구현
- Expert LightRAG 주입 경계와 10명 투자대가 지식베이스 fallback 추가
- `analyze_market_fomo`, `get_fomo_lens` 읽기 전용 MCP 도구 추가
- 고객용 Skill을 메모 없는 자동 시장 분석 흐름으로 변경
- CLI, MCP smoke test, 분석·입력·재현성·JavaScript 구문 테스트 추가
