-- =============================================
-- 샘플 POI 시드 데이터 (서울 강남역 인근)
-- 개발/오프라인 시연에서 Kakao API 없이도 동작하도록 일부 데이터 포함
-- =============================================

INSERT INTO pois (category, name, address, external_id, location)
VALUES
    ('subway', '강남역', '서울특별시 강남구 강남대로 396', 'sub-001',
        ST_SetSRID(ST_MakePoint(127.0276, 37.4979), 4326)::geography),
    ('subway', '역삼역', '서울특별시 강남구 역삼동 825', 'sub-002',
        ST_SetSRID(ST_MakePoint(127.0364, 37.5006), 4326)::geography),
    ('school', '역삼초등학교', '서울특별시 강남구 테헤란로 18길 11', 'sch-001',
        ST_SetSRID(ST_MakePoint(127.0341, 37.5018), 4326)::geography),
    ('hospital', '강남세브란스병원', '서울특별시 강남구 언주로 211', 'hos-001',
        ST_SetSRID(ST_MakePoint(127.0473, 37.4926), 4326)::geography),
    ('park', '도산공원', '서울특별시 강남구 도산대로45길 20', 'park-001',
        ST_SetSRID(ST_MakePoint(127.0382, 37.5237), 4326)::geography),
    ('cafe', '스타벅스 강남역점', '서울특별시 강남구 강남대로 390', 'cafe-001',
        ST_SetSRID(ST_MakePoint(127.0273, 37.4977), 4326)::geography),
    ('department_store', '롯데백화점 강남점', '서울특별시 강남구 도곡로 401', 'dep-001',
        ST_SetSRID(ST_MakePoint(127.0466, 37.4862), 4326)::geography),
    ('bus_stop', '강남역.강남역사거리', '서울특별시 강남구 강남대로', 'bus-001',
        ST_SetSRID(ST_MakePoint(127.0278, 37.4984), 4326)::geography),
    ('convenience_store', 'GS25 강남역점', '서울특별시 강남구 강남대로 398', 'cvs-001',
        ST_SetSRID(ST_MakePoint(127.0280, 37.4980), 4326)::geography)
ON CONFLICT DO NOTHING;
