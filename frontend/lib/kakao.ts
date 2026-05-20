/**
 * Kakao Maps SDK helper.
 *
 * Because the SDK loads via a <Script> tag with autoload=false, we expose
 * a `loadKakaoMaps()` helper that resolves once `kakao.maps` is ready.
 */

declare global {
  interface Window {
    kakao: any;
  }
}

let loadPromise: Promise<typeof window.kakao.maps> | null = null;

export function loadKakaoMaps(): Promise<typeof window.kakao.maps> {
  if (typeof window === "undefined") {
    return Promise.reject(new Error("Kakao Maps can only be loaded on the client."));
  }
  if (loadPromise) return loadPromise;

  loadPromise = new Promise((resolve, reject) => {
    if (!window.kakao || !window.kakao.maps) {
      reject(new Error("Kakao SDK script not loaded. Did you set NEXT_PUBLIC_KAKAO_JS_KEY?"));
      return;
    }
    window.kakao.maps.load(() => resolve(window.kakao.maps));
  });

  return loadPromise;
}
