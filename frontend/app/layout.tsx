import type { Metadata } from "next";
import Script from "next/script";
import "./globals.css";

export const metadata: Metadata = {
  title: "입지 점수 분석",
  description: "한국 부동산 입지 점수 분석 MVP",
};

const KAKAO_KEY = process.env.NEXT_PUBLIC_KAKAO_JS_KEY ?? "";

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ko">
      <body className="min-h-screen bg-slate-50 text-slate-900">
        {/* Kakao Map SDK — loaded with services library for geocoder etc. */}
        {KAKAO_KEY ? (
          <Script
            strategy="beforeInteractive"
            src={`https://dapi.kakao.com/v2/maps/sdk.js?appkey=${KAKAO_KEY}&autoload=false&libraries=services`}
          />
        ) : null}
        {children}
      </body>
    </html>
  );
}
