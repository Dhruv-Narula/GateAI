const CACHE_NAME = "gateai-v1";

self.addEventListener(
    "install",
    () => {
        self.skipWaiting();
    }
);

self.addEventListener(
    "activate",
    (event) => {
        event.waitUntil(
            self.clients.claim()
        );
    }
);
