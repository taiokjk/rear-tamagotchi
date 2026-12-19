// Vietnamese for the game, without touching its strings. Tamaweb's English texts are also its data
// keys and are in every save, so they stay as they are; this rewrites text as it is displayed,
// from dictionaries keyed by the English (web/phone/i18n/vi-*.js). In English nothing here runs:
// no observer, no hooks, no dictionary and no font are loaded.
//
// Dictionary keys:
//   'Back'                          an exact text
//   '{0} will work as {1} for {2}'  {0} {1}: child elements (b, i, span, img, ...) in order
//   'Searching for "{q}"...'        {word}: any text, kept as it is (what the player typed)
//   'You bought {t:item}!'          {t:word}: any text, itself looked up
//   '{n} of {n2} ready'             {n} {n2}...: a number
// A <br> or a block element (div, p, button, ...) ends a sentence: each side is looked up alone.
(() => {
    const SLOT_TAGS = ['B', 'I', 'U', 'EM', 'STRONG', 'SMALL', 'SPAN', 'A', 'IMG', 'SUP', 'SUB', 'LABEL', 'FONT', 'C-SPRITE'];
    const IGNORED_TAGS = ['SCRIPT', 'STYLE', 'INPUT', 'TEXTAREA', 'CANVAS', 'SELECT'];
    const ATTRIBUTES = ['placeholder', 'title'];
    const CACHE_MAX = 2000;
    const MISSES_MAX = 1000;
    const MAX_LENGTH = 4000;
    const TOKEN = /\{(\d+|n\d*|t:\w+|\w+)\}/g;
    // Any text, but never across a child element's slot: "{t:item} (x{n})" must not take "{0} MILK" for the item.
    const CAPTURE = '((?:(?!\\{\\d+\\}).)+?)';
    const NUMBER = '[-+]?\\d[\\d.,:]*%?';
    // Two letters together, or a unit on a number ("5m").
    const HAS_WORD = /\p{L}{2}|\d\p{L}/u;
    const ASCII_WORD = /[A-Za-z]{2}/;
    // A text with these letters is Vietnamese already (ours, or the player's): not worth reporting.
    const VIETNAMESE = /[ăâđêôơưĂÂĐÊÔƠƯ\u0300-\u036f\u1ea0-\u1ef9]|[áàãéèíìóòõúùý]/;

    const collapse = (s) => s.replace(/\s+/g, ' ').trim();
    const escapeRegex = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const isSlotName = (name) => /^\d+$/.test(name);
    const isNumberName = (name) => /^n\d*$/.test(name);
    const firstWord = (s) => {
        const m = /^[^\s{]+/.exec(s);
        return m ? m[0].toLowerCase() : '';
    };

    function compile(key) {
        const names = [];
        let source = '';
        let literal = 0;
        let at = 0;
        key.replace(TOKEN, (whole, name, index) => {
            const before = key.slice(at, index);
            source += escapeRegex(before);
            literal += before.length;
            at = index + whole.length;
            if (isSlotName(name)) {
                source += escapeRegex(whole);
            } else {
                names.push(name);
                source += isNumberName(name) ? '(' + NUMBER + ')' : CAPTURE;
            }
            return whole;
        });
        const tail = key.slice(at);
        source += escapeRegex(tail);
        literal += tail.length;
        const own = key.replace(TOKEN, '').replace(/\s/g, '').length;
        return { regex: new RegExp('^' + source + '$', 'i'), names, literal, own };
    }

    /**
     * entries: {english: vietnamese}. isProtected(text) says a whole text is the player's own (a
     * name) and must not be looked up. onMatchAttempt is called per pattern tried (for tests).
     */
    function createTranslator({ entries = {}, isProtected = () => false, onMatchAttempt = null } = {}) {
        const exact = new Map();
        const exactLower = new Map();
        const buckets = new Map();
        const cache = new Map();
        const missed = new Set();

        function add(more) {
            for (const [rawKey, value] of Object.entries(more || {})) {
                if (typeof value !== 'string') continue;
                const key = collapse(rawKey);
                if (!key) continue;
                const captures = (key.match(TOKEN) || []).some((t) => !isSlotName(t.slice(1, -1)));
                if (!captures) {
                    exact.set(key, value);
                    exactLower.set(key.toLowerCase(), value);
                    continue;
                }
                const pattern = { ...compile(key), value };
                // "{t:state}!" would take every sentence that ends in "!": a pattern that
                // captures free text needs at least two characters of its own.
                if (pattern.names.some((name) => !isNumberName(name)) && pattern.own < 2) continue;
                const word = key.startsWith('{') ? '*' : firstWord(key);
                const list = buckets.get(word) || [];
                list.push(pattern);
                list.sort((a, b) => b.literal - a.literal);
                buckets.set(word, list);
            }
            cache.clear();
        }

        function fill(pattern, match) {
            const captured = {};
            pattern.names.forEach((name, i) => { captured[name] = match[i + 1]; });
            return pattern.value.replace(TOKEN, (whole, name) => {
                if (isSlotName(name) || !(name in captured)) return whole;
                if (!name.startsWith('t:')) return captured[name];
                const inner = lookup(captured[name], true);
                return inner == null ? captured[name] : inner;
            });
        }

        function matchPattern(core) {
            const lists = [buckets.get(firstWord(core)), buckets.get('*')];
            let best = null;
            let bestPattern = null;
            for (const list of lists) {
                if (!list) continue;
                for (const pattern of list) {
                    if (bestPattern && pattern.literal <= bestPattern.literal) break;
                    if (onMatchAttempt) onMatchAttempt(pattern);
                    const m = pattern.regex.exec(core);
                    if (m) { best = m; bestPattern = pattern; break; }
                }
            }
            return bestPattern ? fill(bestPattern, best) : null;
        }

        function find(core) {
            if (exact.has(core)) return exact.get(core);
            const lower = exactLower.get(core.toLowerCase());
            if (lower != null) {
                const shouting = core === core.toUpperCase() && core !== core.toLowerCase();
                return shouting ? lower.toLocaleUpperCase('vi') : lower;
            }
            return matchPattern(core);
        }

        /** The translation of the collapsed text, or null. */
        function lookup(text, quiet) {
            if (typeof text !== 'string' || text.length > MAX_LENGTH) return null;
            const core = collapse(text);
            if (!core || !HAS_WORD.test(core)) return null;
            let protectedText = false;
            try { protectedText = !!isProtected(core); } catch (e) { protectedText = false; }
            if (protectedText) return null;
            let found = cache.get(core);
            if (found === undefined) {
                found = find(core);
                if (cache.size >= CACHE_MAX) cache.delete(cache.keys().next().value);
                cache.set(core, found);
            }
            if (found == null && !quiet) miss(core);
            return found;
        }

        function miss(core) {
            if (missed.size < MISSES_MAX && ASCII_WORD.test(core) && !VIETNAMESE.test(core)) missed.add(core);
        }

        /** A plain text's translation with its own outer whitespace kept, or null. */
        function text(src, quiet) {
            const found = lookup(src, quiet);
            if (found == null) return null;
            const lead = /^\s*/.exec(src)[0];
            const trail = /\s*$/.exec(src)[0];
            return lead + found + trail;
        }

        /** A sentence with {0} {1} slots: the translation and the order its slots come in. */
        function skeleton(src, quiet) {
            const found = lookup(src, quiet);
            if (found == null) return null;
            const order = [];
            found.replace(/\{(\d+)\}/g, (whole, n) => { order.push(Number(n)); return whole; });
            return { out: found, order };
        }

        add(entries);
        return { text, skeleton, add, miss, misses: () => [...missed] };
    }

    // ---- the page ----

    const TEXT = 3;
    const ELEMENT = 1;
    const isText = (n) => n.nodeType === TEXT;
    const isElement = (n) => n.nodeType === ELEMENT;
    const tagOf = (n) => String(n.tagName || '').toUpperCase();
    const isSlot = (n) => isElement(n) && SLOT_TAGS.includes(tagOf(n));

    /**
     * Translates root's tree now and whatever changes in it later. Returns {process, handle,
     * disconnect}; handle takes MutationObserver records. observe: (callback) => observer-like,
     * so tests can drive it by hand.
     */
    function bind(root, translator, { skip = [], quoted = [], observe = null, onTranslated = null } = {}) {
        const written = new WeakMap();
        const skipSelector = skip.join(',');
        // Where the game shows a post or a message, its own or somebody's: a whole sentence the
        // dictionary knows is the game's, a word or two may be a person's and is left.
        const quotedSelector = quoted.join(',');
        const quotedShort = (el, text) => !!(quotedSelector && el.closest && el.closest(quotedSelector)) && collapse(text).split(' ').length < 3;

        const zoned = (el) => !!(el && isElement(el) && skipSelector && el.closest && el.closest(skipSelector));

        function write(node, value) {
            if (node.nodeValue !== value) node.nodeValue = value;
            written.set(node, value);
        }
        const ours = (node) => written.get(node) === node.nodeValue;

        function segmentsOf(el) {
            const segments = [];
            let current = [];
            for (const node of Array.from(el.childNodes || [])) {
                if (isText(node) || isSlot(node)) current.push(node);
                else if (isElement(node)) { segments.push(current); current = []; }
            }
            segments.push(current);
            return segments;
        }

        function skeletonOf(nodes) {
            let n = 0;
            return nodes.map((node) => (isText(node) ? node.nodeValue : '{' + (n++) + '}')).join('');
        }

        function rebuild(el, nodes, out) {
            const slots = nodes.filter(isSlot);
            const texts = nodes.filter(isText);
            const anchor = nodes[nodes.length - 1].nextSibling;
            const used = new Set();
            const sequence = [];
            let at = 0;
            const pushText = (value) => {
                if (!value) return;
                const node = texts.shift() || el.ownerDocument.createTextNode('');
                write(node, value);
                sequence.push(node);
            };
            out.replace(/\{(\d+)\}/g, (whole, n, index) => {
                pushText(out.slice(at, index));
                at = index + whole.length;
                const slot = slots[Number(n)];
                if (slot && !used.has(slot)) { used.add(slot); sequence.push(slot); }
                return whole;
            });
            pushText(out.slice(at));
            for (const slot of slots) if (!used.has(slot)) sequence.push(slot);
            for (const leftover of texts) { write(leftover, ''); sequence.push(leftover); }
            for (const node of sequence) el.insertBefore(node, anchor);
        }

        function translateSegment(el, nodes) {
            const texts = nodes.filter(isText);
            const fresh = texts.filter((t) => HAS_WORD.test(t.nodeValue || '') && !ours(t));
            if (!fresh.length) return;
            if (quotedShort(el, texts.map((t) => t.nodeValue).join(' '))) return;
            const slots = nodes.filter(isSlot);
            if (!slots.length) {
                const whole = texts.map((t) => t.nodeValue).join('');
                const found = translator.text(whole);
                if (found != null) {
                    write(texts[0], found);
                    for (const rest of texts.slice(1)) write(rest, '');
                    if (onTranslated) onTranslated(el, collapse(whole));
                }
                return;
            }
            // An icon or a name before or after a sentence may not be part of it: try the whole
            // run first, then with leading and trailing elements left out, fewest first.
            const blank = (n) => isSlot(n) || !(n.nodeValue || '').trim();
            let lead = 0;
            let trail = 0;
            while (lead < nodes.length && blank(nodes[lead])) lead++;
            while (trail < nodes.length - lead && blank(nodes[nodes.length - 1 - trail])) trail++;
            let result = null;
            let core = nodes;
            search:
            for (let cut = 0; cut <= lead + trail; cut++) {
                for (let from = 0; from <= Math.min(cut, lead); from++) {
                    const back = cut - from;
                    if (back > trail) continue;
                    const run = nodes.slice(from, nodes.length - back);
                    if (!run.length) continue;
                    const found = translator.skeleton(skeletonOf(run), true);
                    if (found) { result = found; core = run; break search; }
                }
            }
            if (!result) core = nodes.slice(lead, nodes.length - trail);
            if (result) {
                const first = core[0];
                const last = core[core.length - 1];
                const before = isText(first) ? /^\s*/.exec(first.nodeValue || '')[0] : '';
                const after = isText(last) ? /\s*$/.exec(last.nodeValue || '')[0] : '';
                rebuild(el, core, before + result.out + after);
                return;
            }
            let any = false;
            for (const t of fresh) {
                const found = translator.text(t.nodeValue, true);
                if (found != null) { write(t, found); any = true; }
            }
            if (!any) translator.miss(collapse(skeletonOf(core.length ? core : nodes)));
        }

        // A field's hint is the game's text; what is typed in the field is not, and is never read.
        function attributes(el) {
            for (const name of ATTRIBUTES) {
                const value = el.getAttribute && el.getAttribute(name);
                if (value && el._i18nAttr !== value) {
                    const found = translator.text(value, true);
                    if (found != null) { el._i18nAttr = found; el.setAttribute(name, found); }
                }
            }
        }

        function own(el) {
            if (!isElement(el) || zoned(el)) return;
            attributes(el);
            if (IGNORED_TAGS.includes(tagOf(el))) return;
            for (const nodes of segmentsOf(el)) if (nodes.length) translateSegment(el, nodes);
        }

        function tree(el) {
            if (!isElement(el) || zoned(el)) return;
            own(el);
            if (IGNORED_TAGS.includes(tagOf(el))) return;
            for (const child of Array.from(el.children || [])) tree(child);
        }

        function handle(records) {
            const deep = new Set();
            const shallow = new Set();
            for (const record of records) {
                if (record.type === 'characterData') {
                    if (!ours(record.target) && record.target.parentNode) shallow.add(record.target.parentNode);
                } else if (record.type === 'attributes') {
                    shallow.add(record.target);
                } else {
                    let touched = false;
                    for (const node of Array.from(record.addedNodes || [])) {
                        if (isElement(node)) { deep.add(node); touched = true; }
                        else if (isText(node) && !ours(node)) touched = true;
                    }
                    if (touched) shallow.add(record.target);
                }
            }
            for (const el of shallow) if (!deep.has(el) && el.isConnected !== false) own(el);
            for (const el of deep) if (el.isConnected !== false) tree(el);
        }

        tree(root);
        let observer = null;
        const make = observe || ((callback) => {
            const o = new MutationObserver(callback);
            o.observe(root, { childList: true, characterData: true, subtree: true, attributes: true, attributeFilter: ATTRIBUTES });
            return o;
        });
        observer = make(handle);
        return { process: tree, handle, disconnect: () => observer && observer.disconnect && observer.disconnect() };
    }

    // ---- which language, and starting ----

    function detectLanguage({ bridge, search } = {}) {
        const asked = /[?&]lang=([a-z]+)/.exec(search || '');
        if (asked) return asked[1] === 'vi' ? 'vi' : 'en';
        try {
            if (bridge && typeof bridge.language === 'function') return bridge.language() === 'vi' ? 'vi' : 'en';
        } catch (e) { /* no answer is English */ }
        return 'en';
    }

    const DICTIONARIES = [
        'glyphs.js', 'vi-core.js', 'vi-app.js', 'vi-handlers-a.js', 'vi-handlers-b.js', 'vi-handlers-c.js', 'vi-activities.js',
        'vi-definitions-a.js', 'vi-definitions-b.js', 'vi-definitions-c.js', 'vi-misc.js',
    ];

    /** English: sets PhoneWorld.lang and t() and stops. Vietnamese: the font, the dictionaries, then the page. */
    function start({ lang, world, loadScript, addFont, install }) {
        world.lang = lang;
        const translator = createTranslator({ isProtected: (text) => world.i18n.isProtected(text) });
        world.i18n = {
            active: lang === 'vi',
            add: translator.add,
            misses: translator.misses,
            translator,
            isProtected: () => false,
            ready: Promise.resolve(),
        };
        world.t = (src) => src;
        if (lang !== 'vi') return world.i18n;
        world.t = (src) => {
            const found = translator.text(src);
            return found == null ? src : found;
        };
        addFont();
        world.i18n.ready = DICTIONARIES.reduce(
            (chain, name) => chain.then(() => loadScript(name)).catch(() => {}),
            Promise.resolve(),
        ).then(() => install(translator)).catch((e) => { if (typeof console !== 'undefined') console.warn('i18n: install', e); });
        return world.i18n;
    }

    const api = { createTranslator, bind, detectLanguage, start, collapse, DICTIONARIES, SLOT_TAGS };
    if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }

    // ---- browser only ----

    window.PhoneI18n = api;
    const world = (window.PhoneWorld = window.PhoneWorld || {});
    const BASE = '../phone/';

    const loadScript = (name) => new Promise((resolve, reject) => {
        const s = document.createElement('script');
        s.src = BASE + 'i18n/' + name;
        s.onload = resolve;
        s.onerror = reject;
        document.head.appendChild(s);
    });

    // PixelColeco's line is 12 px high with accents to row 9; a tone over a circumflex needs two
    // more, so both faces get the taller line. The companion face is listed for its letters only.
    function addFont() {
        document.documentElement.lang = 'vi';
        const style = document.createElement('style');
        style.textContent =
            "@font-face { font-family: 'Pixel'; src: url('resources/font/PixelColeco.otf'); ascent-override: 117.2%; descent-override: 19.6%; line-gap-override: 0%; }\n" +
            "@font-face { font-family: 'Pixel'; src: url('" + BASE + "PixelVi.ttf'); ascent-override: 117.2%; descent-override: 19.6%; line-gap-override: 0%; " +
            'unicode-range: U+0102-0103, U+0110-0111, U+0128-0129, U+0168-0169, U+01A0-01A1, U+01AF-01B0, U+1EA0-1EF9; }';
        document.head.appendChild(style);
    }

    const game = (name) => {
        try { return (0, eval)(name); } catch (e) { return undefined; }
    };

    function playerNames() {
        const names = new Set();
        const App = game('App');
        if (!App) return names;
        const add = (n) => { if (typeof n === 'string' && n.trim()) names.add(collapse(n).toLowerCase()); };
        const def = App.petDefinition;
        add(App.userName);
        if (def) {
            add(def.name);
            (def.friends || []).forEach((f) => add(f && f.name));
            (def.family || []).forEach((pair) => (Array.isArray(pair) ? pair : [pair]).forEach((f) => add(f && f.name)));
        }
        ((App.animals && App.animals.list) || []).forEach((a) => add(a && a.name));
        return names;
    }

    function install(translator) {
        // The names are gathered at most once a second: lookups come in bursts when a menu opens.
        let names = new Set();
        let namesAt = 0;
        world.i18n.isProtected = (text) => {
            const now = Date.now();
            if (now - namesAt > 1000) { names = playerNames(); namesAt = now; }
            return names.has(text.toLowerCase());
        };
        const t = (src) => {
            if (typeof src !== 'string') return src;
            const found = translator.text(src);
            return found == null ? src : found;
        };
        const data = world.i18n.data || {};

        const App = game('App');
        if (App && typeof App.displayMessageBubble === 'function') {
            const bubble = App.displayMessageBubble;
            App.displayMessageBubble = function (content, ...rest) { return bubble.call(this, t(content), ...rest); };
        }
        const Activities = game('Activities');
        if (Activities && typeof Activities.enterDialog === 'function') {
            const dialog = Activities.enterDialog;
            Activities.enterDialog = function (speaker, text, ...rest) { return dialog.call(this, speaker, t(text), ...rest); };
        }
        const draw = CanvasRenderingContext2D.prototype.fillText;
        CanvasRenderingContext2D.prototype.fillText = function (text, ...rest) { return draw.call(this, t(text), ...rest); };
        for (const name of ['alert', 'confirm', 'prompt']) {
            const native = window[name];
            if (typeof native === 'function') window[name] = (message, ...rest) => native.call(window, t(message), ...rest);
        }

        const moment = window.moment;
        if (moment && data.momentLocale) {
            try { moment.defineLocale('vi', data.momentLocale); moment.locale('vi'); } catch (e) { console.warn('i18n: moment locale', e); }
        }
        const wordBank = game('wordBank');
        if (wordBank && data.wordBank) {
            for (const [slot, words] of Object.entries(data.wordBank)) {
                if (Array.isArray(wordBank[slot])) wordBank[slot].splice(0, wordBank[slot].length, ...words);
            }
        }
        installStories(data);

        bind(document.body, translator, {
            skip: ['.cloneables', '.dialog_text', '.notice-letter', '#phone-layer', '[data-i18n-skip]'],
            quoted: ['.post-text', '.post-header'],
            // The game picks the "back" click sound by the button's English text (App.js reads this).
            onTranslated: (el, source) => { if (source.toLowerCase() === 'back' && el.dataset) el.dataset.i18nSource = 'back'; },
        });
    }

    // StoryGen.js is deferred, so it may not have run yet when the dictionaries are in.
    function installStories(data) {
        if (!data.story) return;
        const apply = () => {
            const Generator = game('StoryGenerator');
            const stories = game('STORIES');
            if (!Generator || !stories) return;
            try {
                const g = new Generator();
                g.loadRaw(data.story);
                stories.a0 = g.serialize();
                const deserialize = Generator.prototype.deserialize;
                Generator.prototype.deserialize = function (...args) {
                    if (data.storyStartingWords) this.startingWords = data.storyStartingWords.slice();
                    if (data.storyForbiddenEndWords) this.forbiddenEndWords = [...this.startingWords, ...data.storyForbiddenEndWords];
                    return deserialize.apply(this, args);
                };
            } catch (e) { console.warn('i18n: stories', e); }
        };
        if (document.readyState === 'complete') apply();
        else window.addEventListener('load', apply);
    }

    start({
        lang: detectLanguage({ bridge: window.AndroidPhone, search: location.search }),
        world,
        loadScript,
        addFont,
        install,
    });
})();
