"use client";

import { useState } from "react";
import type { Category, ScoreResponse } from "@/types";
import { CATEGORY_META } from "@/types";

export function CategoryBreakdown({ data }: { data: ScoreResponse }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-slate-900">카테고리별 점수</h2>
      <ul className="mt-4 space-y-3">
        {data.categories.map((cat) => (
          <CategoryRow key={cat.code} cat={cat} />
        ))}
      </ul>
    </div>
  );
}

function CategoryRow({ cat }: { cat: Category }) {
  const [open, setOpen] = useState(false);
  const meta = CATEGORY_META[cat.code];
  const isNegative = cat.score < 0;
  const absScore = Math.abs(cat.score);
  const fill = Math.min(100, absScore * 2);

  return (
    <li>
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-center justify-between text-sm hover:text-slate-700"
      >
        <span className="flex items-center gap-2 text-slate-700">
          <span className="text-base">{cat.icon}</span>
          <span className="font-medium">{cat.label_ko}</span>
          <span className="text-xs text-slate-400">
            ({cat.contributing.length}개 요인)
          </span>
        </span>
        <span
          className={`font-semibold ${
            isNegative ? "text-rose-600" : "text-slate-900"
          }`}
        >
          {isNegative ? "" : "+"}
          {cat.score}
        </span>
      </button>
      <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-slate-100">
        <div
          className="h-full rounded-full transition-all"
          style={{
            width: `${fill}%`,
            backgroundColor: isNegative ? "#ef4444" : meta.color,
          }}
        />
      </div>
      {open && cat.contributing.length > 0 && (
        <ul className="mt-2 ml-6 space-y-1 text-xs text-slate-500">
          {cat.contributing.map((c, idx) => (
            <li key={idx} className="flex justify-between">
              <span>· {c.reason}</span>
              <span
                className={
                  c.delta < 0 ? "text-rose-600 font-medium" : "text-emerald-600 font-medium"
                }
              >
                {c.delta > 0 ? "+" : ""}
                {c.delta}
              </span>
            </li>
          ))}
        </ul>
      )}
    </li>
  );
}
