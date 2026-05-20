"use client";

import { useState } from "react";
import { AddressInput } from "@/components/AddressInput";
import { CategoryBreakdown } from "@/components/CategoryBreakdown";
import { MapView } from "@/components/MapView";
import { ScoreCard } from "@/components/ScoreCard";
import { fetchScore, LocationApiError } from "@/lib/api";
import type { ScoreResponse } from "@/types";

export default function Home() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<ScoreResponse | null>(null);

  async function handleSubmit(address: string) {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchScore(address);
      setData(result);
    } catch (err) {
      if (err instanceof LocationApiError) {
        setError(err.message);
      } else if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("알 수 없는 오류가 발생했습니다.");
      }
      setData(null);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="mx-auto max-w-6xl px-4 py-10 sm:py-14">
      <header className="mb-8">
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
          입지 점수 분석 <span className="ml-2 align-middle text-xs font-medium text-slate-400">v2</span>
        </h1>
        <p className="mt-2 text-slate-600">
          교통·교육·생활·자연·투자·리스크 6개 카테고리로 한국 부동산 입지를 점수화합니다.
          GTX 예정역, 명문 학군, 혐오시설(NIMBY) 페널티까지 반영합니다.
        </p>
      </header>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <AddressInput onSubmit={handleSubmit} loading={loading} />
      </section>

      {error && (
        <div className="mt-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {data && (
        <section className="mt-8 grid gap-6 lg:grid-cols-3">
          <div className="space-y-6 lg:col-span-1">
            <ScoreCard data={data} />
            <CategoryBreakdown data={data} />
          </div>
          <div className="lg:col-span-2">
            <MapView data={data} />
          </div>
        </section>
      )}

      {!data && !error && (
        <p className="mt-6 text-sm text-slate-500">
          위 입력란에 주소를 넣고 ‘점수 계산’을 눌러보세요.
        </p>
      )}

      <footer className="mt-16 border-t border-slate-200 pt-6 text-xs text-slate-400">
        © {new Date().getFullYear()} Location Score MVP. Powered by Kakao Local API.
      </footer>
    </main>
  );
}
