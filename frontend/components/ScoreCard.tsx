"use client";

import type { ScoreResponse } from "@/types";
import { gradeColor } from "@/types";

export function ScoreCard({ data }: { data: ScoreResponse }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs uppercase tracking-wider text-slate-500">
            종합 입지 점수
          </p>
          <p
            className={`mt-1 text-5xl font-bold ${
              data.final_score < 0 ? "text-rose-600" : "text-slate-900"
            }`}
          >
            {data.final_score > 0 ? "+" : ""}
            {data.final_score}
          </p>
          <p className="mt-1 text-[11px] text-slate-400">
            S+ 200↑ · S 150 · A 100 · B 60 · C 20 · D 0↓
          </p>
        </div>
        <div
          className="flex h-20 w-20 items-center justify-center rounded-2xl text-2xl font-bold text-white shadow-sm"
          style={{ backgroundColor: gradeColor(data.grade) }}
        >
          {data.grade}
        </div>
      </div>
      <div className="mt-4 text-sm text-slate-600">
        <p className="font-medium text-slate-700">{data.normalized_address}</p>
        <p className="mt-0.5 text-xs text-slate-400">
          ({data.coordinates.lat.toFixed(5)}, {data.coordinates.lng.toFixed(5)})
        </p>
      </div>
      {(() => {
        const riskCat = data.categories.find((c) => c.code === "risk");
        const riskScore = riskCat?.score ?? 0;
        if (riskScore < 0) {
          return (
            <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              ⚠️ 반경 내 혐오시설로 {riskScore}점 감점 (총 {data.nimby_facilities.length}곳 탐지)
            </div>
          );
        }
        if (data.nimby_facilities.length > 0) {
          return (
            <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
              ℹ️ 근처에 혐오시설 {data.nimby_facilities.length}곳이 있지만 반경 밖이라 점수에는 반영되지 않았습니다.
            </div>
          );
        }
        return null;
      })()}
    </div>
  );
}
