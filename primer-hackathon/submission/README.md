# FOMO Shield

FOMO Shield는 KOSPI와 KOSDAQ의 시장 심리를 네 가지 렌즈로 빠르게 살펴보는 Codex 플러그인 프로토타입입니다. 사용자는 시장과 렌즈를 선택해 자동 분석 결과를 확인하고, 원할 때 해당 분석에 연결된 개인 메모를 남겨 다시 찾을 수 있습니다.

현재 시장·뉴스 수치는 모두 **결정론적 데모 데이터**입니다. 미래 수익률을 예측하거나 매수·매도·보유를 추천하지 않습니다.

## 주요 기능

- **지수**: 현재 지수, 1일·5일 등락률, 시장 온도, 시장 국면
- **산업**: 업종별 등락률·거래대금·순매수 집중도와 레이더 차트
- **변동성**: 20일 실현변동성, 시장 흐름 전환 강도·날짜·방향, 시장 날씨
- **소식**: 전서구 아이콘, 뉴스량과 감성 변화, 데모 뉴스
- **나의 기록**: 선택한 시장·렌즈·분석 수치와 함께 개인 메모 저장, 목록 조회, 검색
- **투자 원칙**: 시장 상태와 관련된 10명 투자대가의 원칙과 최대 3개 확인 질문
- **운영 기능**: 기존 기업용 시장 데이터 검증·재계산·배포·감사 흐름 유지

분석 엔진은 거래대금·개인 순매수·뉴스량의 평소 대비 변화, 변동성 흐름의 전환, 설명 가능한 시장 국면 규칙을 결합합니다. 기술적인 계산 용어는 고객 화면에 노출하지 않습니다.

## 제출 구조

```text
submission.zip
├── src/
│   ├── .codex-plugin/plugin.json
│   ├── .mcp.json
│   ├── .app.json
│   ├── skills/
│   │   ├── fomo-shield-investor/SKILL.md
│   │   └── fomo-shield-market-operator/SKILL.md
│   ├── server/
│   │   ├── analytics/
│   │   ├── fixtures/
│   │   ├── tools/
│   │   ├── tests/
│   │   ├── cli.py
│   │   ├── smoke_test.py
│   │   └── mcp_server.py
│   ├── expert_lightrag/
│   └── prototype/kavest-note.html
├── README.md
└── logs/codex-worklog.md
```

ZIP으로 제출할 때 최상위에 `src/`, `README.md`, `logs/`가 바로 보여야 합니다.

## 데이터 흐름

```text
KOSPI/KOSDAQ 선택
  -> 75거래일 시장·업종·뉴스 데모 fixture
  -> 평소 대비 변화 + 흐름 전환 + 시장 국면 분석
  -> 통합 FOMO 압력과 4개 렌즈 결과
  -> 시장 상태를 투자 원칙 검색 질의로 변환
  -> Expert LightRAG 또는 결정론적 지식베이스 fallback
  -> 쉬운 고객 문장 + 관련 원칙 + 최대 3개 질문

선택한 렌즈 + 개인 메모
  -> 인증 사용자 전용 비공개 저장소
  -> 개인 메모 LightRAG 또는 결정론적 fallback 검색
  -> 날짜·시장·렌즈별 나의 기록
```

공통 시장 레코드는 `date`, `market`, `index_close`, `return_1d`, `return_5d`, `turnover`, `turnover_20d_avg`, `individual_net_buy`, `foreign_net_buy`, `institution_net_buy`, `advancers`, `decliners`, `realized_volatility_20d`, `news_count`, `news_count_30d_avg`, `news_sentiment`, `sector_metrics`를 포함합니다.

## 실행 방법

Python 3.10 이상을 권장합니다. 외부 Python 패키지는 필요하지 않습니다.

```powershell
cd src
python -m server.cli --market KOSDAQ
python -m server.cli --market KOSPI --lens volatility
```

데모 fixture를 동일하게 다시 생성할 수 있습니다.

```powershell
cd src
python -m server.fixtures.generate_demo_data
```

화면은 [src/prototype/kavest-note.html](src/prototype/kavest-note.html)을 브라우저로 열면 됩니다. 데스크톱에서는 왼쪽에 연동 대상 MTS 예시, 오른쪽에 독립 FOMO Shield 플러그인이 표시됩니다. MTS의 `FOMO Shield 열기` 버튼으로 플러그인을 호출하고, 플러그인에서 KOSPI 또는 KOSDAQ과 지수·산업·변동성·소식 렌즈를 선택합니다.

## MCP 실행과 테스트

플러그인 루트인 `src/`에서 stdio MCP 서버를 실행합니다. `.mcp.json`도 같은 명령을 사용합니다.

```powershell
cd src
python server/mcp_server.py
```

고객용 읽기 전용 도구:

- `analyze_market_fomo`: `market`에 `KOSPI` 또는 `KOSDAQ` 입력
- `get_fomo_lens`: `market`과 `index | sector | volatility | news` 입력

두 도구는 `readOnlyHint=true`, `destructiveHint=false`입니다. 직접 JSON-RPC를 작성하지 않고도 MCP 호출 흐름을 바로 확인할 수 있습니다.

인증 사용자용 개인 메모 도구:

- `save_market_note`: 선택한 시장·렌즈·현재 분석과 개인 메모를 추가 저장
- `list_market_notes`: 최근 개인 메모를 날짜 역순으로 조회
- `search_market_notes`: 개인 메모 안에서 관련 기록 검색

저장은 기존 기록을 덮어쓰거나 삭제하지 않습니다. 목록과 검색은 읽기 전용이며 다른 사용자의 기록을 반환하지 않습니다.

```powershell
cd src
python -m server.smoke_test
```

기존 호환 도구와 기업용 도구도 유지됩니다. 기업용 쓰기 도구는 서명 토큰과 역할 검사를 거칩니다.

## 데모 시나리오

1. 왼쪽 MTS 예시 화면에서 `FOMO Shield 열기`를 누릅니다.
2. 오른쪽 플러그인에서 `KOSDAQ`을 선택합니다.
3. 통합 화면에서 과열 국면과 높은 FOMO 압력을 확인합니다.
4. `산업`을 눌러 2차전지에 모인 거래·순매수·뉴스 관심을 확인합니다.
5. `변동성`을 눌러 안정장에서 높은 변동성으로 바뀐 시점과 시장 날씨를 확인합니다.
6. `소식`을 눌러 평소보다 늘어난 뉴스량과 데모 뉴스 목록을 확인합니다.
7. 렌즈 상세 패널을 눌러 해당 분석에 연결된 메모를 남깁니다.
8. `나의 기록`에서 날짜·시장·렌즈별 메모를 확인하고 검색합니다.
9. 멍거·막스·그레이엄 등 검색된 원칙과 최대 3개의 확인 질문으로 투자 근거를 다시 점검합니다.

## 실제 KRX 연동 경계

외부 데이터 교체 지점은 `MarketAnalyticsService`가 읽는 시장 이력 공급부입니다. 실제 운영에서는 `server/fixtures/market_history.json`과 `demo_news.json` 대신 다음 계약을 만족하는 KRX Adapter를 주입합니다.

- 시장별 최소 60거래일을 날짜 오름차순으로 반환
- README에 적힌 공통 스키마와 업종 배열을 반환
- 단위와 결측치 정책을 Adapter에서 정규화
- 데이터 기준시각, 출처, 지연 여부를 함께 제공
- 뉴스 공급자는 동일 날짜 기준의 수량·감성·제목 목록을 반환

분석 모듈과 MCP 응답 계약은 Adapter 교체와 독립적으로 유지합니다. 실시간 주문·잔고·개인 식별 데이터는 이 경계에 포함하지 않습니다.

## LightRAG 연결

`expert_lightrag/advisor.py`는 투자 원칙 검색과 개인 메모 검색에 실제 LightRAG 함수를 주입할 수 있는 인터페이스를 제공합니다. 실행 환경에서 LightRAG를 사용할 수 없으면 투자 원칙은 `investor_principles.json`, 개인 메모는 사용자에게 격리된 기록 목록을 사용하는 결정론적 fallback으로 검색합니다. 고객 화면에는 내부 검색 방식 대신 관련 원칙과 본인의 기록만 표시합니다.

## 검증

```powershell
cd src
python -m unittest discover -s server/tests -v
python -m server.smoke_test
```

테스트는 정상 시장 분류, 이상 신호 상승, 변동성 전환, 공포 국면, 재현성, 잘못된 MCP 입력 거부, 원칙 검색, 개인 메모 저장·검색·사용자 격리, 도구 annotation, HTML JavaScript 문법을 확인합니다.

## 현재 제한사항

- 모든 시장·업종·뉴스 데이터는 2026-07-10 기준 데모 fixture입니다.
- 규칙과 점수는 해커톤 설명용 초기 버전이며 실제 투자 성과로 검증되지 않았습니다.
- 실제 LightRAG 런타임이 없으면 로컬 지식베이스 fallback을 사용합니다.
- 정적 HTML 데모의 메모는 해당 브라우저의 `localStorage`에만 저장됩니다. 실제 플러그인은 인증된 MCP 개인 저장소를 사용합니다.
- 개인 메모 검색은 Decision Memory Graph가 아니며 반복 행동을 자동 판정하지 않습니다.
- 실제 뉴스 원문, KRX 실시간 피드, 증권 계좌, 주문 기능과 연결하지 않습니다.
- 시장 분석은 심리 점검을 위한 정보이며 금융 자문이 아닙니다.
