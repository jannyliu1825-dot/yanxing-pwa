/* sw.js - 鹽行居 PWA Service Worker
 * ------------------------------------------------------------
 * 策略：
 *  1. App Shell（index.html / manifest.json / icons）在安裝時預先快取
 *  2. 同網域的靜態資源  -> Cache First（先讀快取，沒有才打網路）
 *  3. 頁面導覽請求(HTML) -> Network First（優先拿最新內容，離線時退回快取）
 *  4. 第三方 CDN 資源(Tailwind / FontAwesome / Google Fonts / 圖片)
 *     -> Stale-While-Revalidate（先給快取秒開，背景同時更新快取）
 * ------------------------------------------------------------ */

const CACHE_VERSION = "v1.0.0";
const APP_SHELL_CACHE = `yanxing-shell-${CACHE_VERSION}`;
const RUNTIME_CACHE = `yanxing-runtime-${CACHE_VERSION}`;

// 需要在安裝階段就先快取起來的核心檔案
const APP_SHELL_FILES = [
  "./",
  "./index.html",
  "./manifest.json",
  "./icons/icon-72x72.png",
  "./icons/icon-96x96.png",
  "./icons/icon-128x128.png",
  "./icons/icon-144x144.png",
  "./icons/icon-152x152.png",
  "./icons/icon-180x180.png",
  "./icons/icon-192x192.png",
  "./icons/icon-384x384.png",
  "./icons/icon-512x512.png",
  "./icons/icon-maskable-192x192.png",
  "./icons/icon-maskable-512x512.png",
];

/* -------------------- install -------------------- */
self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(APP_SHELL_CACHE)
      .then((cache) => cache.addAll(APP_SHELL_FILES))
      .then(() => self.skipWaiting())
  );
});

/* -------------------- activate -------------------- */
self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter(
              (key) => key !== APP_SHELL_CACHE && key !== RUNTIME_CACHE
            )
            .map((key) => caches.delete(key))
        )
      )
      .then(() => self.clients.claim())
  );
});

/* -------------------- fetch -------------------- */
self.addEventListener("fetch", (event) => {
  const { request } = event;

  // 只處理 GET 請求，其他方法（POST 等）一律放行給網路
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  const isSameOrigin = url.origin === self.location.origin;

  // 1) 頁面導覽（點連結 / 重新整理）-> Network First
  if (request.mode === "navigate") {
    event.respondWith(networkFirst(request));
    return;
  }

  // 2) 同網域靜態資源（含 icons）-> Cache First
  if (isSameOrigin) {
    event.respondWith(cacheFirst(request));
    return;
  }

  // 3) 跨網域 CDN 資源（Tailwind、FontAwesome、Google Fonts、Unsplash 圖片等）
  //    -> Stale While Revalidate
  event.respondWith(staleWhileRevalidate(request));
});

/* -------------------- 快取策略函式 -------------------- */

async function cacheFirst(request) {
  const cached = await caches.match(request);
  if (cached) return cached;

  try {
    const response = await fetch(request);
    return await putInCache(RUNTIME_CACHE, request, response);
  } catch (err) {
    // 靜態資源離線又沒快取時，沒有更好的退路，直接拋出
    throw err;
  }
}

async function networkFirst(request) {
  try {
    const response = await fetch(request);
    return await putInCache(APP_SHELL_CACHE, request, response);
  } catch (err) {
    const cached = await caches.match(request);
    if (cached) return cached;
    // 離線且無快取時，退回快取中的首頁作為最後手段
    const fallback = await caches.match("./index.html");
    if (fallback) return fallback;
    throw err;
  }
}

async function staleWhileRevalidate(request) {
  const cached = await caches.match(request);

  const networkFetch = fetch(request)
    .then((response) => putInCache(RUNTIME_CACHE, request, response))
    .catch(() => cached); // 網路失敗就靜靜地維持原本的快取

  return cached || networkFetch;
}

async function putInCache(cacheName, request, response) {
  // 只快取成功的回應，避免把錯誤頁或不透明的失敗結果存起來
  if (response && response.ok) {
    const cache = await caches.open(cacheName);
    cache.put(request, response.clone());
  }
  return response;
}

/* -------------------- 讓網頁可主動觸發更新 -------------------- */
self.addEventListener("message", (event) => {
  if (event.data === "SKIP_WAITING") {
    self.skipWaiting();
  }
});
