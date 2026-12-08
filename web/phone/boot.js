window.gtag = () => {};
window.rudderanalytics = { track() {}, page() {}, identify() {}, load() {} };

// Origins the game may fetch besides its own. script.google.com is App.apiService
// (Tamaweb's online pet features, kept as gameplay). Mirrored by the WebView in Task 5.
window.REAR_FETCH_ALLOWLIST = ['https://script.google.com'];

(() => {
    const realFetch = window.fetch.bind(window);
    window.fetch = (input, init) => {
        let origin;
        try {
            const url = new URL(typeof input === 'string' ? input : (input && input.url) || String(input), location.href);
            origin = url.protocol === 'data:' || url.protocol === 'blob:' ? location.origin : url.origin;
        } catch (e) {
            return Promise.reject(new TypeError('Blocked fetch: invalid URL'));
        }
        if (origin === location.origin || window.REAR_FETCH_ALLOWLIST.includes(origin)) {
            return realFetch(input, init);
        }
        return Promise.reject(new TypeError('Blocked fetch to ' + origin));
    };

    // Tamaweb's handleServiceWorker returns early when there is no serviceWorker.
    Object.defineProperty(navigator, 'serviceWorker', { value: undefined, configurable: true });
})();
