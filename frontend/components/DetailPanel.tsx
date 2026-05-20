"use client";

import type { ScoreResponse } from "@/types";
import { CATEGORY_META, POI_LABEL_KO, gradeColor } from "@/types";

type Props = {
  data: ScoreResponse;
  onClose: () => void;
};

/**
 * Sliding side panel shown when the user clicks a point on the map.
 * Shows the score breakdown and a few nearby facilities.
 */
export function DetailPanel({ data, onClose }: Props) {
  return (
    <div className="fixed right-0 top-0 z-30 h-full w-full max-w-md overflow-y-auto border-l border-slate-200 bg-white shadow-2xl">
      <div className="sticky top-0 flex items-center justify-between border-b border-slate-200 bg-white px-5 py-4">
        <h2 className="text-base font-semibold text-slate-900">선택 지점 상세</h2>
        <button
          type="button"
          onClick={onClose}
          aria-label="닫기"
          className="rounded-md p-1 text-slate-500 hover:bg-slate-100"
        >
          ✕
        </button>
      </div>

      <div className="px-5 py-5">
        <p className="text-xs text-slate-400">{data.normalized_address}</p>
        <div className="mt-2 flex items-center gap-3">
          <div
            className="flex h-14 w-14 items-center justify-center rounded-xl text-lg font-bold text-white"
            style={{ backgroundColor: gradeColor(data.grade) }}
          >
            {data.grade}
          </div>
          <div>
            <p
              className={`text-3xl font-bold ${
                data.final_score < 0 ? "text-rose-600" : "text-slate-900"
              }`}
            >
              {data.final_score > 0 ? "+" : ""}
              {data.final_score}
            </p>
          </div>
        </div>

        <h3 className="mt-6 text-xs font-semibold uppercase tracking-wider text-slate-500">
          카테고리
        </h3>
        <ul className="mt-2 space-y-2">
          {data.categories.map((c) => {
            const isNeg = c.score < 0;
            const meta = CATEGORY_META[c.code];
            return (
              <li
                key={c.code}
                className="flex items-center justify-between rounded-lg border border-slate-100 px-3 py-2"
              >
                <span className="flex items-center gap-2 text-sm text-slate-700">
                  <span
                    className="inline-block h-2.5 w-2.5 rounded-full"
                    style={{ backgroundColor: isNeg ? "#ef4444" : meta.color }}
                  />
                  {c.icon} {c.label_ko}
                </span>
                <span
                  className={`text-sm font-semibold ${
                    isNeg ? "text-rose-600" : "text-slate-900"
                  }`}
                >
                  {isNeg ? "" : "+"}
                  {c.score}
                </span>
              </li>
            );
          })}
        </ul>

        {data.nimby_facilities.length > 0 && (
          <>
            <h3 className="mt-6 text-xs font-semibold uppercase tracking-wider text-rose-600">
              ⚠️ 주변 혐오시설
            </h3>
            <ul className="mt-2 space-y-1.5 text-xs">
              {data.nimby_facilities.slice(0, 5).map((f, idx) => (
                <li key={idx} className="flex justify-between text-slate-600">
                  <span>
                    {POI_LABEL_KO[f.category] ?? f.category} · {f.name}
                  </span>
                  <span className="text-slate-400">
                    {Math.round(f.distance_m)}m
                  </span>
                </li>
              ))}
            </ul>
          </>
        )}

        <h3 className="mt-6 text-xs font-semibold uppercase tracking-wider text-slate-500">
          주변 시설 (가까운 순)
        </h3>
        <ul className="mt-2 space-y-1.5 text-xs">
          {data.nearby_facilities
            .filter((f) => !["incinerator", "prison", "funeral", "factory"].includes(f.category))
            .sort((a, b) => a.distance_m - b.distance_m)
            .slice(0, 12)
            .map((f, idx) => (
              <li key={idx} className="flex justify-between text-slate-600">
                <span className="truncate pr-2">
                  <span className="text-slate-400">
                    [{POI_LABEL_KO[f.category] ?? f.category}]
                  </span>{" "}
                  {f.name}
                </span>
                <span className="shrink-0 text-slate-400">
                  {Math.round(f.distance_m)}m
                </span>
              </li>
            ))}
        </ul>
      </div>
    </div>
  );
}
