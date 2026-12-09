// Pure helpers for the opened-envelope card that announces a notification: what text it shows and
// where it sits over the game canvas. No DOM here; notice-world.js draws it, and CSS clamps the lines.
(() => {
    const MAX_CHARS = 200;

    /** The body as one string, capped so a huge message never reaches the DOM. */
    function excerpt(notice, opts = {}) {
        const maxChars = opts.maxChars ?? MAX_CHARS;
        const lines = Array.isArray(notice.lines) ? notice.lines.filter((l) => typeof l === 'string' && l.trim()) : [];
        const src = lines.length ? lines.join(' ') : (typeof notice.text === 'string' ? notice.text : '');
        const flat = src.replace(/\s+/g, ' ').trim();
        if (flat.length <= maxChars) return flat;
        return flat.slice(0, maxChars - 1).replace(/[\s.,;:!?-]+$/, '') + '\u2026';
    }

    /** What the card prints. A redacted notice (locked phone) has no title and no body. */
    function cardModel(notice, opts) {
        const title = typeof notice.title === 'string' ? notice.title.trim() : '';
        return { app: notice.app || notice.pkg || '', title, body: excerpt(notice, opts) };
    }

    /**
     * CSS placement for a card over the game canvas. gamePx units are canvas pixels (96 wide).
     * The card is centred on the envelope but kept left of rightLimit, so it never reaches the
     * camera's tap area on the right; `bottom` is the envelope's bottom edge in CSS px.
     */
    function placeCard(rect, env, opts = {}) {
        const gameW = opts.gameW ?? 96;
        const cardW = opts.cardW ?? 48;
        const rightLimit = opts.rightLimit ?? 64;
        const k = rect.width / gameW;
        const centre = env.x + env.w / 2;
        const leftGame = Math.max(0, Math.min(centre - cardW / 2, rightLimit - cardW));
        return {
            left: rect.left + leftGame * k,
            width: cardW * k,
            bottom: rect.top + (env.y + env.h) * k,
            rightGame: leftGame + cardW,
        };
    }

    const api = { excerpt, cardModel, placeCard };
    if (typeof window !== 'undefined') window.NoticeCard = api;
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
