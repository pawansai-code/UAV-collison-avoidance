const CACHE_NAME = "map-tiles-v1";

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);

  if (!url.hostname.includes("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile")) {
    return;
  }

  event.respondWith(
    caches.open(CACHE_NAME).then(async (cache) => {
      const cached = await cache.match(event.request);

      if (cached) {
        return cached;
      }

      try {
        const response = await fetch(event.request);

        if (response.ok) {
          cache.put(event.request, response.clone());
        }

        return response;
      } catch {
        return new Response(null, { status: 503 });
      }
    })
  );
});