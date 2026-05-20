# 아키텍처 설계서

본 문서는 입지 점수 분석 플랫폼 MVP의 핵심 아키텍처 결정과 그 배경, 그리고 향후 확장 로드맵을 설명합니다.

---

## 1. 전체 구성도

```
┌─────────────────────┐         ┌───────────────────────────┐
│                     │  HTTPS  │                           │
│   Next.js (App)     │ ──────► │   FastAPI (REST)          │
│   - Kakao Map SDK   │ ◄────── │   - Geocoding             │
│   - 점수 시각화      │  JSON   │   - POI 수집 (병렬)        │
│                     │         │   - Scoring Engine        │
└─────────────────────┘         └───────────────────────────┘
                                          │  asyncpg
                                          ▼
                                ┌───────────────────────────┐
                                │   PostgreSQL + PostGIS    │
                                │   - pois (캐시, GIST)     │
                                │   - score_history         │
                                │   - categories            │
                                └───────────────────────────┘

  외부 의존:
  - Kakao Local API (주소 검색 / 카테고리 검색 / 키워드 검색)
```

---

## 2. 레이어 분리 (Clean Architecture 변형)

```
backend/app
├── api/            # 1) Presentation: HTTP 인터페이스, 라우팅, 직렬화
│   ├── deps.py     #    DI 헬퍼
│   └── v1/         #    버전드 라우터
├── schemas/        # 2) DTO: 입출력 Pydantic 모델 (API 계약)
├── services/       # 3) Application/Domain: 비즈니스 로직 (프레임워크 독립)
│   ├── kakao_client.py
│   ├── geocoding_service.py
│   ├── poi_service.py
│   └── scoring_service.py
├── models/         # 4) Persistence: SQLAlchemy ORM 모델
├── db/             #    엔진/세션 팩토리
├── core/           # 5) Cross-cutting: 설정, 로깅, 예외
└── utils/          #    순수 유틸 (거리 계산 등)
```

### 의도

- **API 레이어는 서비스 레이어에만 의존**합니다. 서비스 레이어는 ORM/HTTP 클라이언트에 의존하지만, **FastAPI 자체에는 의존하지 않습니다**. 즉, 서비스는 그대로 CLI 배치, Celery worker, AI 학습 파이프라인에서 재사용할 수 있습니다.
- **도메인 예외(`app.core.exceptions`)** 를 정의하고 `main.py`의 예외 핸들러에서 HTTP 응답으로 일괄 변환합니다. 서비스 레이어는 `HTTPException`을 직접 raise 하지 않습니다.
- **Pydantic 스키마(`schemas/`)** 와 **ORM 모델(`models/`)** 을 분리해, DB 스키마 변경이 API 계약을 직접 깨뜨리지 않도록 합니다.

---

## 3. 비동기 I/O 전략

| 항목 | 선택 | 이유 |
| --- | --- | --- |
| 웹 프레임워크 | FastAPI + Uvicorn | async 네이티브, 자동 OpenAPI |
| HTTP 클라이언트 | `httpx.AsyncClient` | 외부 API 호출을 비동기로 |
| DB 드라이버 | `asyncpg` (via SQLAlchemy 2.x async) | 이벤트 루프 점유 없음 |
| 병렬 호출 | `asyncio.gather` | 8개 카테고리 POI 검색을 동시 호출 |

POI 카테고리가 8개이고 각 호출이 평균 200ms 걸린다고 가정할 때, 순차 호출이면 1.6s이지만 병렬이면 ~250ms로 단축됩니다.

---

## 4. Kakao API 호출 안정성

`app.services.kakao_client.KakaoClient`는 다음을 책임집니다.

1. **재시도** — `tenacity`로 네트워크/TransportError 지수 백오프 (최대 3회).
2. **레이트 리미트** — Kakao가 429 응답 시 `RateLimitedByUpstreamError`로 변환 → 클라이언트에 429로 노출.
3. **타입 안전 예외** — HTTPException 대신 도메인 예외만 raise.
4. **공유 클라이언트** — `httpx.AsyncClient`를 모듈 싱글톤으로 재사용 (연결 풀 효율 ↑).

추후 Redis 캐시를 추가하면 동일 좌표/카테고리 호출을 60초 캐싱하여 외부 호출량을 줄일 수 있습니다.

---

## 5. 점수 엔진(`ScoringService`)의 순수성

`ScoringService.score()`는 **부수효과가 없는 순수 함수**입니다. 입력은 카테고리별 시설 리스트, 출력은 `ScoreBreakdown` 데이터 클래스. 이는 다음을 가능하게 합니다.

- **유닛 테스트 용이성**: 외부 의존성 없이 100% 결정적 테스트.
- **배치 작업 재사용**: 야간 배치로 행정동 격자별 점수를 계산하여 히트맵 캐시를 생성할 때 동일 함수 호출.
- **개인화 확장**: `ScoringService(rules=...)` 에 사용자별 가중치를 주입해 같은 시설 데이터로 다른 점수 산출.

현재 가중치 로직은 "반경 내에 1개 이상 있으면 가중치 100% 부여" 방식이지만, 향후 **선형 감쇠**(거리 0→200점, radius→0점) 또는 **지수 감쇠**로 교체하기 용이하도록 룰 객체에 `decay` 필드를 추가하는 것이 자연스러운 확장입니다.

---

## 6. DB 설계

| 테이블 | 목적 | 비고 |
| --- | --- | --- |
| `pois` | Kakao POI 캐시 | `location` 컬럼은 `geography(Point, 4326)` + GIST 인덱스 |
| `score_history` | 사용자 요청 이력 | 시계열 추세 / 같은 주소 재요청 캐시 |
| `categories` | 카테고리 메타데이터 | 추후 관리자 UI에서 가중치 편집 가능 |

`geography` 타입을 선택한 이유는 `ST_DWithin(loc, point, meters)`가 **미터 단위**로 동작해 별도 투영 변환이 필요 없기 때문입니다.

---

## 7. 환경변수 / 설정 관리

- `pydantic-settings`의 `BaseSettings`로 단일 진실원(`Settings` 객체) 관리.
- 모든 모듈은 `get_settings()`를 통해 접근 (캐시된 싱글톤).
- 점수 가중치는 `.env`의 `SCORING_CONFIG_JSON` JSON 문자열로 오버라이드 가능 (운영 중 핫픽스 용이).

---

## 8. 로깅

- `loguru` 단일 sink + stdlib logging 인터셉터로 Uvicorn/SQLAlchemy 로그까지 통합.
- 운영 환경에서는 JSON sink로 전환하기 쉽도록 `configure_logging()`에서 한 곳에서 제어.

---

## 9. 프론트엔드 아키텍처

- **Next.js 14 App Router** — 서버 컴포넌트 활용 가능하지만 현재는 클라이언트 컴포넌트 중심 (Kakao Map SDK가 브라우저 전용).
- **TailwindCSS** 로 디자인 토큰 통일 (`brand` 컬러 정의).
- **타입 안정성** — 백엔드 응답 타입을 `types/index.ts`에 명시. 추후 OpenAPI Generator로 자동 동기화 가능.
- **API 클라이언트(`lib/api.ts`)** — 에러 응답을 `LocationApiError`로 변환하여 UI 분기 단순화.
- **지도 SDK 로딩** — `<Script strategy="beforeInteractive">` + `kakao.maps.load()` 콜백 패턴으로 SSR/CSR 모두 안전.

---

## 10. 확장 로드맵

### 10.1 AI 추천 시스템
- `ScoringService`를 통해 산출된 카테고리별 점수 벡터를 **입력 피처**로 사용.
- 매물 임베딩 + 사용자 임베딩 (좋아요/스크랩 기반) → 코사인 유사도로 추천.
- Celery + Redis로 임베딩 비동기 생성.

### 10.2 부동산 투자 분석
- `score_history`에 시계열로 점수 변화 추적 → 인프라 신설/철수에 따른 입지 가치 변동 분석.
- 외부 데이터 결합:
  - 국토부 실거래가 API → 가격 시계열
  - 통계청 인구 데이터 → 수요 예측
- "입지 점수 ↑ + 가격 정체" 매물을 저평가 후보로 스코어링.

### 10.3 사용자별 점수 모델
- DB에 `user_scoring_profiles` 테이블 추가 (사용자 ID, 카테고리별 weight JSON).
- `ScoringService(rules=user_profile.rules)` 주입으로 즉시 개인화 점수 산출.
- 신혼부부(어린이집·소아과 가중치 ↑), 1인 가구(편의점·헬스장 가중치 ↑) 등 프리셋 제공.

### 10.4 히트맵 분석
- 야간 배치로 행정동/격자(예: 250m 정사각형) 중심점에 대해 점수 계산 후 `score_grid` 테이블에 저장.
- 프론트엔드에서 Mapbox GL JS의 heatmap layer 또는 Kakao Map의 polygon overlay로 시각화.
- 일별 갱신 → 인프라 변화에 따른 핫존 이동 추적.

---

## 11. 트레이드오프 정리

| 결정 | 대안 | 채택 이유 |
| --- | --- | --- |
| 동기 vs 비동기 FastAPI | sync (Flask) | 외부 API 호출이 다수 — async 이점 명확 |
| ORM (SQLAlchemy) vs Raw SQL | raw asyncpg | 모델/마이그레이션 자동화 우선, 핫패스만 raw로 전환 가능 |
| Kakao Maps vs Mapbox | Mapbox/Leaflet | 한국 POI 정확도 + 한글 라벨 우위 |
| 가중치=설정 vs 가중치=DB | DB | MVP는 설정값(.env), v1.0에서 DB로 이전해 관리자 UI에 연결 |
| 점수 = 이진(in-radius) | 거리 감쇠 함수 | MVP 단순성, 추후 `decay` 필드로 확장 예정 |

---

## 12. 디렉토리 컨벤션 요약

- `__init__.py` 는 빈 파일로 유지 (re-export는 별도 모듈에서).
- 타입 힌트는 `from __future__ import annotations` + PEP 604 (`X | None`) 스타일.
- 서비스 클래스 메서드는 가능한 한 짧게, 외부 의존성은 생성자에서 주입(테스트 용이성).
