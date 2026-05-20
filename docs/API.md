# API 명세

기본 URL: `http://localhost:8000`
모든 응답은 `application/json` (orjson).

> Swagger UI: `/docs` · ReDoc: `/redoc`

---

## 공통 에러 응답

```json
{
  "error": {
    "code": "address_not_found",
    "message": "주소를 찾을 수 없습니다: ...",
    "detail": { "query": "..." }
  }
}
```

| HTTP | code | 의미 |
| --- | --- | --- |
| 404 | `address_not_found` | 주소가 Kakao에서 매칭되지 않음 |
| 429 | `upstream_rate_limited` | Kakao API 레이트리미트에 막힘 |
| 502 | `external_api_error` | Kakao API 비정상 응답 |
| 502 | `geocoding_error` | 지오코딩 결과 파싱 실패 |
| 500 | `configuration_error` / `internal_server_error` | 서버 측 오류 |

자체 레이트 리미트(분당 60회, IP 기준)는 별도 처리되며 `slowapi`의 기본 429 응답을 반환합니다.

---

## GET `/`

서버 메타 정보.

```json
{ "name": "location-score-api", "env": "development", "version": "0.1.0" }
```

---

## GET `/api/v1/health`

헬스체크.

```json
{ "status": "ok" }
```

---

## POST `/api/v1/address/geocode`

주소 → 좌표 변환만 수행.

### 요청

```json
{ "address": "서울특별시 강남구 테헤란로 152" }
```

### 응답

```json
{
  "address": "서울특별시 강남구 테헤란로 152",
  "normalized_address": "서울 강남구 역삼동 ...",
  "road_address": "서울 강남구 테헤란로 152",
  "coordinates": { "lat": 37.5006, "lng": 127.0364 },
  "region_1depth": "서울",
  "region_2depth": "강남구",
  "region_3depth": "역삼동"
}
```

---

## POST `/api/v1/score`

주소 → 점수 산출 (지오코딩 + POI 검색 + 점수 계산).

### 요청

```json
{ "address": "서울특별시 강남구 테헤란로 152" }
```

### 응답 (예시)

```json
{
  "address": "서울특별시 강남구 테헤란로 152",
  "normalized_address": "서울 강남구 역삼동 ...",
  "coordinates": { "lat": 37.5006, "lng": 127.0364 },
  "total_score": 87,
  "grade": "A",
  "category_scores": {
    "subway": 25, "school": 15, "hospital": 10, "park": 10,
    "cafe": 10, "department_store": 10, "bus_stop": 10, "convenience_store": 5
  },
  "matched_counts": {
    "subway": 2, "school": 3, "hospital": 8, "park": 1,
    "cafe": 5, "department_store": 1, "bus_stop": 4, "convenience_store": 12
  },
  "nearby_facilities": [
    {
      "category": "subway",
      "name": "역삼역 1번 출구",
      "address": "서울 강남구 역삼동",
      "lat": 37.5006, "lng": 127.0364,
      "distance_m": 84.2,
      "place_url": "http://place.map.kakao.com/..."
    }
  ]
}
```

`nearby_facilities`는 카테고리별 최대 10개까지 반환합니다.

---

## 향후 추가 예정 엔드포인트

- `POST /api/v1/score/batch` — 좌표/주소 리스트를 한 번에 점수 계산 (배치/히트맵 빌드용).
- `GET /api/v1/score/history?address=...` — `score_history` 테이블에서 시계열 조회.
- `POST /api/v1/score/personal` — 사용자별 가중치 프로파일을 받아 즉석 재계산.
