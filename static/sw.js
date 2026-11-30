/* Minimal pass-through Service Worker enabling PWA install on Chromium/Edge without caching live API calls */

self.addEventListener("install", () => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", (event) => {
  // Always bypass cache for API endpoints and serve fresh local files
  event.respondWith(fetch(event.request));
});
