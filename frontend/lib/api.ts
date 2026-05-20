import type { ApiError, GridResponse, ScoreResponse } from "@/types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export class LocationApiError extends Error {
  code: string;
  detail?: Record<string, unknown>;
  constructor(payload: ApiError["error"]) {
    super(payload.message);
    this.code = payload.code;
    this.detail = payload.detail;
  }
}

async function postJson<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    let payload: ApiError | null = null;
    try {
      payload = (await res.json()) as ApiError;
    } catch {
      // ignore
    }
    if (payload?.error) throw new LocationApiError(payload.error);
    throw new Error(`API error: HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export const fetchScore = (address: string) =>
  postJson<ScoreResponse>("/api/v1/score", { address });

export const fetchScoreByCoord = (lat: number, lng: number) =>
  postJson<ScoreResponse>("/api/v1/score/coord", { lat, lng });

export const fetchGrid = (
  center_lat: number,
  center_lng: number,
  radius_m: number = 2000,
  grid_size: number = 5,
) =>
  postJson<GridResponse>("/api/v1/score/grid", {
    center_lat,
    center_lng,
    radius_m,
    grid_size,
  });
