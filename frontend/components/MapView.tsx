"use client";

import { useEffect, useRef, useState } from "react";
import { fetchGrid, fetchScoreByCoord, LocationApiError } from "@/lib/api";
import { loadKakaoMaps } from "@/lib/kakao";
import {
  GridCell,
  POI_COLOR,
  POI_LABEL_KO,
  ScoreResponse,
  gradeColor,
} from "@/types";
import { DetailPanel } from "@/components/DetailPanel";

type Props = {
  data: ScoreResponse;
};

/**
 * Interactive Kakao Map.
 *
 * Renders:
 * - A central marker at the geocoded address
 * - 500m / 1000m circular guides
 * - Color-coded markers for every facility, with a popup info window
 * - Map-click handler -> reverse score that point and open a side panel
 * - Heatmap toggle: pre-computes an N×N grid of scores and renders translucent circles
 */
export function MapView({ data }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<any>(null);
  const heatmapShapesRef = useRef<any[]>([]);

  const [detail, setDetail] = useState<ScoreResponse | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [heatmapLoading, setHeatmapLoading] = useState(false);
  const [heatmapOn, setHeatmapOn] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Initialize the map once per `data` (address) change.
  useEffect(() => {
    let cancelled = false;

    async function init() {
      try {
        const maps = await loadKakaoMaps();
        if (cancelled || !containerRef.current) return;

        const center = new maps.LatLng(data.coordinates.lat, data.coordinates.lng);
        const map = new maps.Map(containerRef.current, {
          center,
          level: 5,
        });
        mapRef.current = map;

        // --- Center marker ---
        new maps.Marker({ position: center, map, title: data.normalized_address });

        // --- Guide circles ---
        [500, 1000].forEach((radius, idx) => {
          new maps.Circle({
            center,
            radius,
            strokeWeight: 1,
            strokeColor: "#3B82F6",
            strokeOpacity: 0.4,
            strokeStyle: idx === 0 ? "solid" : "shortdash",
            fillColor: "#3B82F6",
            fillOpacity: 0.04,
            map,
          });
        });

        // --- Facility markers ---
        data.nearby_facilities.forEach((f) => {
          const color = POI_COLOR[f.category] ?? "#64748b";
          const label = POI_LABEL_KO[f.category] ?? f.category;
          const svg = encodeURIComponent(`
            <svg xmlns='http://www.w3.org/2000/svg' width='22' height='22'>
              <circle cx='11' cy='11' r='8' fill='${color}' stroke='white' stroke-width='2'/>
            </svg>`);
          const image = new maps.MarkerImage(
            `data:image/svg+xml;charset=utf-8,${svg}`,
            new maps.Size(22, 22),
            { offset: new maps.Point(11, 11) }
          );
          const marker = new maps.Marker({
            position: new maps.LatLng(f.lat, f.lng),
            image,
            map,
            title: f.name,
          });
          const info = new maps.InfoWindow({
            content: `
              <div style="padding:8px 10px;font-size:12px;min-width:160px;">
                <div style="font-weight:600;color:#0f172a;">${escapeHtml(f.name)}</div>
                <div style="margin-top:2px;color:#64748b;">${label} · ${Math.round(f.distance_m)}m</div>
                ${f.address ? `<div style="margin-top:2px;color:#94a3b8;font-size:11px;">${escapeHtml(f.address)}</div>` : ""}
              </div>`,
          });
          maps.event.addListener(marker, "mouseover", () => info.open(map, marker));
          maps.event.addListener(marker, "mouseout", () => info.close());
        });

        // --- NIMBY markers (red triangles) ---
        data.nimby_facilities.forEach((f) => {
          const svg = encodeURIComponent(`
            <svg xmlns='http://www.w3.org/2000/svg' width='24' height='24'>
              <polygon points='12,2 22,22 2,22' fill='#dc2626' stroke='white' stroke-width='2'/>
              <text x='12' y='19' text-anchor='middle' font-size='11' fill='white' font-weight='bold'>!</text>
            </svg>`);
          const image = new maps.MarkerImage(
            `data:image/svg+xml;charset=utf-8,${svg}`,
            new maps.Size(24, 24),
            { offset: new maps.Point(12, 12) }
          );
          const marker = new maps.Marker({
            position: new maps.LatLng(f.lat, f.lng),
            image,
            map,
            title: f.name,
          });
          const info = new maps.InfoWindow({
            content: `
              <div style="padding:8px 10px;font-size:12px;min-width:160px;">
                <div style="font-weight:600;color:#dc2626;">⚠️ ${escapeHtml(f.name)}</div>
                <div style="margin-top:2px;color:#64748b;">
                  ${POI_LABEL_KO[f.category] ?? f.category} · ${Math.round(f.distance_m)}m
                </div>
              </div>`,
          });
          maps.event.addListener(marker, "mouseover", () => info.open(map, marker));
          maps.event.addListener(marker, "mouseout", () => info.close());
        });

        // --- Click handler: reverse-score the clicked point ---
        maps.event.addListener(map, "click", async (mouseEvent: any) => {
          const latlng = mouseEvent.latLng;
          const lat = latlng.getLat();
          const lng = latlng.getLng();
          setDetailLoading(true);
          setError(null);
          try {
            const result = await fetchScoreByCoord(lat, lng);
            setDetail(result);
          } catch (err) {
            const msg =
              err instanceof LocationApiError
                ? err.message
                : err instanceof Error
                ? err.message
                : "에러";
            setError(msg);
          } finally {
            setDetailLoading(false);
          }
        });
      } catch (err) {
        console.error("[MapView] init failed", err);
      }
    }

    init();
    return () => {
      cancelled = true;
      // Clear any leftover heatmap shapes when the map remounts.
      heatmapShapesRef.current.forEach((s) => s.setMap?.(null));
      heatmapShapesRef.current = [];
    };
  }, [data]);

  async function toggleHeatmap() {
    const maps = await loadKakaoMaps().catch(() => null);
    if (!maps || !mapRef.current) return;

    // Hide if already on.
    if (heatmapOn) {
      heatmapShapesRef.current.forEach((s) => s.setMap(null));
      heatmapShapesRef.current = [];
      setHeatmapOn(false);
      return;
    }

    setHeatmapLoading(true);
    setError(null);
    try {
      const grid = await fetchGrid(
        data.coordinates.lat,
        data.coordinates.lng,
        2000,
        5
      );
      grid.cells.forEach((cell) => drawHeatCell(maps, mapRef.current, cell));
      setHeatmapOn(true);
    } catch (err) {
      const msg =
        err instanceof LocationApiError
          ? err.message
          : err instanceof Error
          ? err.message
          : "히트맵 로드 실패";
      setError(msg);
    } finally {
      setHeatmapLoading(false);
    }
  }

  function drawHeatCell(maps: any, map: any, cell: GridCell) {
    const color = gradeColor(cell.grade);
    const circle = new maps.Circle({
      center: new maps.LatLng(cell.lat, cell.lng),
      radius: 220,
      strokeWeight: 0,
      fillColor: color,
      fillOpacity: 0.35,
      map,
    });
    // Lightweight label
    const label = new maps.CustomOverlay({
      position: new maps.LatLng(cell.lat, cell.lng),
      content: `<div style="background:rgba(255,255,255,0.9);border:1px solid ${color};color:${color};font-weight:700;border-radius:9999px;padding:1px 6px;font-size:11px;">${cell.final_score}</div>`,
      yAnchor: 0.5,
      xAnchor: 0.5,
    });
    label.setMap(map);
    heatmapShapesRef.current.push(circle, label);
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={toggleHeatmap}
          disabled={heatmapLoading}
          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:opacity-60"
        >
          {heatmapLoading
            ? "히트맵 계산 중..."
            : heatmapOn
            ? "히트맵 끄기"
            : "🗺️ 주변 히트맵 생성"}
        </button>
        <span className="text-xs text-slate-500">
          지도의 빈 곳을 클릭하면 해당 위치의 점수를 분석합니다
        </span>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
          {error}
        </div>
      )}

      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div ref={containerRef} className="h-[520px] w-full" />
      </div>

      {detailLoading && (
        <div className="fixed right-4 top-4 z-30 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-600 shadow-md">
          분석 중...
        </div>
      )}

      {detail && (
        <DetailPanel data={detail} onClose={() => setDetail(null)} />
      )}
    </div>
  );
}

function escapeHtml(s: string): string {
  return s.replace(/[&<>"']/g, (c) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[c] as string));
}
