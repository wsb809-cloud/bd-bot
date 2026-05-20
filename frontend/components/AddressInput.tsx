"use client";

import { useState, FormEvent } from "react";

type Props = {
  onSubmit: (address: string) => void;
  loading?: boolean;
};

export function AddressInput({ onSubmit, loading }: Props) {
  const [value, setValue] = useState("서울특별시 강남구 테헤란로 152");

  const handleSubmit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!value.trim() || loading) return;
    onSubmit(value.trim());
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="flex flex-col gap-2 sm:flex-row sm:items-stretch"
    >
      <input
        type="text"
        placeholder="예) 서울특별시 강남구 테헤란로 152"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        disabled={loading}
        className="flex-1 rounded-xl border border-slate-300 bg-white px-4 py-3 text-slate-900 shadow-sm outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/20 disabled:opacity-60"
      />
      <button
        type="submit"
        disabled={loading || !value.trim()}
        className="rounded-xl bg-brand px-6 py-3 font-semibold text-white shadow-sm transition hover:bg-brand-dark disabled:cursor-not-allowed disabled:opacity-60"
      >
        {loading ? "분석 중..." : "점수 계산"}
      </button>
    </form>
  );
}
