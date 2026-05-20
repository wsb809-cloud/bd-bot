-- =============================================
-- 데이터베이스 초기화 (PostGIS extension + 스키마)
-- 컨테이너 최초 기동 시 자동 실행됩니다.
-- =============================================

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pg_trgm;  -- 주소 부분일치 검색용

-- ---------------------------------------------
-- POI 캐시 테이블
-- ---------------------------------------------
CREATE TABLE IF NOT EXISTS pois (
    id              BIGSERIAL PRIMARY KEY,
    category        VARCHAR(32)   NOT NULL,
    name            VARCHAR(255)  NOT NULL,
    address         VARCHAR(512),
    external_id     VARCHAR(64),
    location        GEOGRAPHY(POINT, 4326) NOT NULL,
    created_at      TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_pois_category    ON pois (category);
CREATE INDEX IF NOT EXISTS ix_pois_location    ON pois USING GIST (location);
CREATE INDEX IF NOT EXISTS ix_pois_external_id ON pois (external_id);

-- ---------------------------------------------
-- 점수 산출 이력 (시계열 / 캐시)
-- ---------------------------------------------
CREATE TABLE IF NOT EXISTS score_history (
    id                  BIGSERIAL PRIMARY KEY,
    address             VARCHAR(512)  NOT NULL,
    normalized_address  VARCHAR(512)  NOT NULL,
    location            GEOGRAPHY(POINT, 4326) NOT NULL,
    total_score         INT           NOT NULL,
    grade               VARCHAR(2)    NOT NULL,
    category_scores     JSONB         NOT NULL,
    matched_counts      JSONB         NOT NULL,
    created_at          TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_score_history_address ON score_history (address);
CREATE INDEX IF NOT EXISTS ix_score_history_location ON score_history USING GIST (location);

-- ---------------------------------------------
-- 카테고리 정의 (선택) - 추후 확장 가중치/메타 관리용
-- ---------------------------------------------
CREATE TABLE IF NOT EXISTS categories (
    code            VARCHAR(32) PRIMARY KEY,
    label_ko        VARCHAR(64) NOT NULL,
    default_radius  INT         NOT NULL,
    default_weight  INT         NOT NULL
);

INSERT INTO categories (code, label_ko, default_radius, default_weight) VALUES
    ('subway',            '지하철역',  500,  25),
    ('school',            '초등학교',  700,  15),
    ('hospital',          '병원',     1000,  10),
    ('park',              '공원',      800,  10),
    ('cafe',              '카페',      500,   5),
    ('department_store',  '백화점',   1500,  10),
    ('bus_stop',          '버스정류장', 300,  10),
    ('convenience_store', '편의점',    300,   5)
ON CONFLICT (code) DO NOTHING;
