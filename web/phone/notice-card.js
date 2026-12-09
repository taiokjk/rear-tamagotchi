// Pure helpers for the opened-envelope card that announces a notification: what text it shows and
// where it sits over the game canvas. No DOM here; notice-world.js draws it.
(() => {
    const MAX_LINES = 3;
    const PER_LINE = 26;

    // Greedy word wrap to `perLine` characters; a word longer than a line is cut.
    function wrap(text, perLine) {
        const out = [];
        for (const para of String(text).split(/\r?\n/)) {
            let cur = '';
            for (let word of para.split(/\s+/).filter(Boolean)) {
                while (word.length > perLine) {
                    if (cur) { out.push(cur); cur = ''; }
                    out.push(word.slice(0, perLine));
                    word = word.slice(perLine);
                }
                if (!cur) cur = word;
                else if (cur.length + 1 + word.length <= perLine) cur += ' ' + word;
                else { out.push(cur); cur = word; }
            }
            if (cur) out.push(cur);
        }
        return out;
    }

    /** At most maxLines lines of body; the last is ellipsised when there was more. */
    function excerpt(notice, opts = {}) {
        const maxLines = opts.maxLines ?? MAX_LINES;
        const perLine = opts.perLine ?? PER_LINE;
        const lines = Array.isArray(notice.lines) ? notice.lines.filter((l) => typeof l === 'string' && l.trim()) : [];
        const src = lines.length ? lines.join('\n') : (typeof notice.text === 'string' ? notice.text : '');
        const all = wrap(src, perLine);
        if (all.length <= maxLines) return all;
        const kept = all.slice(0, maxLines);
        const last = kept[maxLines - 1];
        kept[maxLines - 1] = (last.length >= perLine ? last.slice(0, perLine - 1) : last).replace(/[\s.,;:!?-]+$/, '') + '\u2026';
        return kept;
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

    const api = { excerpt, cardModel, placeCard, wrap };
    if (typeof window !== 'undefined') window.NoticeCard = api;
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
