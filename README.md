# 입지 점수 분석 플랫폼 (Location Score MVP)

한국 주소를 입력하면 주변 인프라(지하철·학교·병원·공원·카페 등)와의 거리에 가중치를 적용해 **입지 점수**를 계산해주는 풀스택 MVP 프로젝트입니다.

> 본 저장소는 부동산 입지 분석 SaaS의 초석으로 설계되었으며, 추후 AI 추천, 투자 분석, 히트맵 시각화로 확장하기 위한 **클린 아키텍처**를 따릅니다.

---

## 주요 기능

| 단계 | 설명 |
| --- | --- |
| 1 | 사용자가 한국 도로명/지번 주소 입력 |
| 2 | Kakao Local API로 주소 → 좌표(위경도) 변환 |
| 3 | Kakao Map Category API로 반경 내 카테고리별 시설 검색 |
| 4 | 헤버사인(Haversine) 공식으로 거리 계산 |
| 5 | 카테고리별 가중치를 적용해 점수 산출 |
| 6 | 총점/카테고리 점수/등급(S/A/B/C) 반환 |
| 7 | 프론트엔드에서 Kakao Map 위에 시각화 |

## 인프라 카테고리

지하철역, 학교(초·중·고), 백화점, 병원, 공원, 스타벅스, 버스정류장, 편의점

자세한 점수 산정 로직은 [`docs/SCORING.md`](docs/SCORING.md) 참조.

---

## 기술 스택

- **Backend**: Python 3.11, FastAPI, SQLAlchemy 2.x, asyncpg, httpx, Pydantic v2
- **Frontend**: Next.js 14 (App Router), React 18, TailwindCSS 3, TypeScript
- **Map**: Kakao Map JavaScript SDK (Leaflet도 대안으로 사용 가능)
- **Database**: PostgreSQL 16 + PostGIS 3 (지리 인덱스)
- **Infra**: Docker Compose, Uvicorn, Alembic(마이그레이션)

---

## 빠른 시작

### 1. 사전 준비

- Docker & Docker Compose
- Kakao Developers 가입 후 **REST API 키**와 **JavaScript 키** 발급
  - https://developers.kakao.com → 내 애플리케이션
  - 플랫폼 설정 → Web 사이트 도메인에 `http://localhost:3000` 등록

### 2. 환경변수 설정

```bash
cp backend/.env.example backend/.env
cp frontend/.env.local.example frontend/.env.local
```

각 파일에서 다음 값을 채워주세요:

- `KAKAO_REST_API_KEY` (백엔드)
- `NEXT_PUBLIC_KAKAO_JS_KEY` (프론트엔드)

### 3. 전체 실행 (Docker Compose)

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend Swagger: http://localhost:8000/docs
- Postgres: localhost:5432 (user: `locuser`, pass: `locpass`, db: `locdb`)

### 4. 로컬 개발 (Docker 없이)

#### 백엔드

```bash
cd backend
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# Postgres + PostGIS는 별도로 띄워야 합니다 (docker compose up db만 실행해도 OK)
uvicorn app.main:app --reload --port 8000
```

#### 프론트엔드

```bash
cd frontend
npm install
npm run dev
```

---

## 폴더 구조

```
bd-bot/
├── backend/                FastAPI 백엔드
│   ├── app/
│   │   ├── api/            라우터 (v1)
│   │   ├── core/           설정·로깅·예외
│   │   ├── db/             세션·초기화
│   │   ├── models/         SQLAlchemy 모델
│   │   ├── schemas/        Pydantic 스키마
│   │   ├── services/       비즈니스 로직 (Kakao, 거리, 점수)
│   │   ├── utils/          공통 유틸 (헤버사인 등)
│   │   └── main.py
│   ├── tests/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/               Next.js 14 (App Router)
│   ├── app/
│   ├── components/
│   ├── lib/
│   ├── types/
│   ├── package.json
│   └── Dockerfile
├── db/
│   ├── init.sql            PostGIS 확장 + 테이블 DDL
│   └── seed_data.sql       샘플 POI
├── docs/
│   ├── ARCHITECTURE.md     아키텍처 설계 결정
│   ├── API.md              API 명세
│   └── SCORING.md          점수 산정 로직
├── docker-compose.yml
└── README.md
```

---

## API 빠른 사용 예시

```bash
curl -X POST http://localhost:8000/api/v1/score \
  -H "Content-Type: application/json" \
  -d '{"address": "서울특별시 강남구 테헤란로 152"}'
```

응답 예:

```json
{
  "address": "서울특별시 강남구 테헤란로 152",
  "coordinates": {"lat": 37.5006, "lng": 127.0364},
  "total_score": 87,
  "grade": "A",
  "category_scores": {
    "subway": 25,
    "school": 12,
    "hospital": 10,
    "park": 8,
    "cafe": 7,
    "department_store": 10,
    "bus_stop": 8,
    "convenience_store": 7
  },
  "nearby_facilities": [ ... ]
}
```

자세한 API 명세는 [`docs/API.md`](docs/API.md) 또는 `/docs` Swagger UI 참조.

---

## 아키텍처 / 확장 로드맵

- 클린 아키텍처(레이어 분리), 비동기 I/O(httpx + asyncpg), DI(의존성 주입)
- 향후 확장 포인트:
  - 사용자별 가중치 모델(개인화 점수)
  - AI 기반 매물 추천 엔진
  - 시계열 가격 데이터와 결합한 투자 분석
  - 행정동 단위 히트맵 분석

자세한 내용은 [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) 참조.

---

## 라이선스

MIT
