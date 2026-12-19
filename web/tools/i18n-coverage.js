#!/usr/bin/env node
// Lists English text in Tamaweb's source that no Vietnamese dictionary entry covers.
//
//   node web/tools/i18n-coverage.js                         every game file
//   node web/tools/i18n-coverage.js --file Activities.js    one file
//   node web/tools/i18n-coverage.js --file app/handlers.js --lines 1-3600
//
// It reads string literals, drops what is plainly not shown to the player (paths, class names,
// ids; and the strings listed in i18n-not-display.txt), and lays each remaining literal out the
// way the page's translator meets it (web/phone/i18n.js: sentences end at <br> and block
// elements, inline elements are {0} {1} slots). A sentence is
//   covered    when the translator finds it, trying each ${...} as a text, a number and an element;
//   LOOSE      when its words are inside some dictionary key but the translator would not find it
//              as written (often a sentence joined from several literals: read the source);
//   uncovered  otherwise.
// It is a report to work from, not a proof: the Chrome harness (PhoneWorld.i18n.misses()) is the
// check of what the page really shows.
const fs = require('node:fs');
const path = require('node:path');
const I18n = require('../phone/i18n.js');

const ROOT = path.resolve(__dirname, '../..');
const GAME = path.join(ROOT, 'Tamaweb');
const DICTIONARY_DIR = path.join(ROOT, 'web/phone/i18n');
const FILES = [
    'src/App.js', 'src/UiHelper.js', 'src/Main.js', 'src/app/handlers.js', 'src/app/scene.js', 'src/Activities.js',
    'src/Definitions.js', 'src/Missions.js', 'src/Pet.js', 'src/PetDefinition.js', 'src/Object2d.js', 'src/Drawer.js',
    'src/Animal.js', 'src/Plant.js', 'src/Prefab.js', 'index.html',
];
const HOLE = '\u0001';
// A literal given to one of these properties is shown, whatever it looks like.
const DISPLAY_KEYS = new Set([
    'name', 'label', 'title', 'text', 'description', 'headline', 'acceptLabel', 'declineLabel', 'shortName', 'msg',
    'placeholder', 'skillDescription', 'accept', 'cancel', 'content', 'info', 'body', 'message', 'hint', 'subtitle',
]);
const REGEX_MAY_FOLLOW = new Set(['(', ',', '=', ':', '[', '!', '&', '|', '?', '{', '}', ';', '+', '-', '*', '%', '<', '>', '~', '^', '\n']);

const unescape = (s) => s.replace(/\\(u\{[0-9a-fA-F]+\}|u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|[\s\S])/g, (whole, c) => {
    if (c === 'n') return '\n';
    if (c === 't') return '\t';
    if (c === 'r') return '';
    if (c[0] === 'u' && c.length > 1) return String.fromCodePoint(parseInt(c.replace(/[u{}]/g, ''), 16));
    if (c[0] === 'x' && c.length > 1) return String.fromCharCode(parseInt(c.slice(1), 16));
    return c === '\n' ? '' : c;
});

/** Every string and template literal: {text, line, keyBefore, isKey}. A template's ${...} becomes \u0001. */
function extractLiterals(source, firstLine = 1) {
    const out = [];
    let i = 0;
    let line = firstLine;
    let lastSignificant = '\n';
    const n = source.length;

    const context = (start, end) => ({
        keyBefore: (/([A-Za-z_$][\w$]*)\s*:\s*$/.exec(source.slice(Math.max(0, start - 60), start)) || [])[1] || null,
        isKey: /^\s*:(?!:)/.test(source.slice(end, end + 20)),
    });

    function readTemplate(start) {
        // start is just past the opening backtick; returns the index past the closing one.
        let text = '';
        let j = start;
        const startLine = line;
        while (j < n && source[j] !== '`') {
            if (source[j] === '\\') { text += source.slice(j, j + 2); j += 2; continue; }
            if (source[j] === '$' && source[j + 1] === '{') {
                let depth = 1;
                let k = j + 2;
                const exprLine = line;
                while (k < n && depth > 0) {
                    const c = source[k];
                    if (c === '{') depth++;
                    else if (c === '}') depth--;
                    else if (c === '`') {
                        // A nested template: skip it whole, it is read again with the expression.
                        k = skipTemplate(k + 1) - 1;
                    } else if (c === '"' || c === "'") {
                        k = skipQuoted(k) - 1;
                    }
                    if (source[k] === '\n') line++;
                    k++;
                }
                const expression = source.slice(j + 2, k - 1);
                out.push(...extractLiterals(expression, exprLine));
                text += HOLE;
                j = k;
                continue;
            }
            if (source[j] === '\n') line++;
            text += source[j];
            j++;
        }
        out.push({ text: unescape(text), line: startLine, ...context(start - 1, j + 1) });
        return j + 1;
    }

    function skipQuoted(at) {
        const quote = source[at];
        let j = at + 1;
        while (j < n && source[j] !== quote && source[j] !== '\n') j += source[j] === '\\' ? 2 : 1;
        return j + 1;
    }

    function skipTemplate(start) {
        let j = start;
        while (j < n && source[j] !== '`') {
            if (source[j] === '\\') { j += 2; continue; }
            if (source[j] === '$' && source[j + 1] === '{') {
                let depth = 1;
                j += 2;
                while (j < n && depth > 0) {
                    if (source[j] === '{') depth++;
                    else if (source[j] === '}') depth--;
                    else if (source[j] === '`') j = skipTemplate(j + 1) - 1;
                    else if (source[j] === '"' || source[j] === "'") j = skipQuoted(j) - 1;
                    j++;
                }
                continue;
            }
            j++;
        }
        return j + 1;
    }

    while (i < n) {
        const c = source[i];
        if (c === '\n') { line++; i++; continue; }
        if (c === ' ' || c === '\t' || c === '\r') { i++; continue; }
        if (c === '/' && source[i + 1] === '/') { while (i < n && source[i] !== '\n') i++; continue; }
        if (c === '/' && source[i + 1] === '*') {
            const end = source.indexOf('*/', i + 2);
            const stop = end < 0 ? n : end + 2;
            line += (source.slice(i, stop).match(/\n/g) || []).length;
            i = stop;
            continue;
        }
        if (c === '/' && (REGEX_MAY_FOLLOW.has(lastSignificant) || /(?:return|typeof|case)\s*$/.test(source.slice(Math.max(0, i - 8), i)))) {
            let j = i + 1;
            let inClass = false;
            while (j < n && source[j] !== '\n' && (inClass || source[j] !== '/')) {
                if (source[j] === '\\') j++;
                else if (source[j] === '[') inClass = true;
                else if (source[j] === ']') inClass = false;
                j++;
            }
            i = j + 1;
            lastSignificant = 'r';
            continue;
        }
        if (c === '"' || c === "'") {
            const end = skipQuoted(i);
            out.push({ text: unescape(source.slice(i + 1, end - 1)), line, ...context(i, end) });
            i = end;
            lastSignificant = 's';
            continue;
        }
        if (c === '`') {
            i = readTemplate(i + 1);
            lastSignificant = 's';
            continue;
        }
        lastSignificant = c;
        i++;
    }
    return out.sort((a, b) => a.line - b.line);
}

const collapse = (s) => s.replace(/\s+/g, ' ').trim();

const looksLikeCode = (s) =>
    /^[.#]/.test(s) || /[=;{}<>\\]|\/\/|\.(png|ogg|mp3|wav|gif|jpe?g|js|css|json|html)\b/i.test(s) ||
    /^[\w-]+(\s+[\w-]+)*$/.test(s) && /(^|\s)[a-z0-9]+[-_][a-z0-9_-]+/.test(s) ||
    /^[a-z]+[A-Z]\w*$/.test(s) || /^(rgba?|hsla?|var|calc|url)\(/.test(s) || /^\w+:\w/.test(s) || /^[A-Z0-9_]+$/.test(s) && s.includes('_');

/** The pieces of a literal that read as text for the player. */
function fragmentsOf(literal, { display = false } = {}) {
    const text = typeof literal === 'string' ? literal : literal.text;
    const html = text.includes('<') && /<\/?[a-zA-Z!][^>]*>/.test(text);
    const pieces = text
        .replace(/<!--[\s\S]*?-->/g, HOLE)
        .replace(/<\/?[a-zA-Z][^>]*>/g, HOLE)
        .replace(/&nbsp;/g, ' ')
        .split(HOLE)
        .map(collapse)
        .filter(Boolean);
    return pieces.filter((piece) => {
        if (!/[A-Za-z]{2}/.test(piece)) return false;
        if (looksLikeCode(piece)) return false;
        if (display || html) return true;
        return piece.includes(' ') || /^[A-Z][a-z]/.test(piece);
    });
}

function loadDictionaries() {
    const all = {};
    const world = { i18n: { add: (entries) => Object.assign(all, entries), data: {} } };
    const before = { PhoneWorld: globalThis.PhoneWorld, window: globalThis.window };
    globalThis.PhoneWorld = world;
    globalThis.window = globalThis;
    try {
        for (const name of fs.existsSync(DICTIONARY_DIR) ? fs.readdirSync(DICTIONARY_DIR).sort() : []) {
            if (!/^vi-.*\.js$/.test(name)) continue;
            const file = path.join(DICTIONARY_DIR, name);
            delete require.cache[require.resolve(file)];
            require(file);
        }
    } finally {
        globalThis.PhoneWorld = before.PhoneWorld;
        if (before.window === undefined) delete globalThis.window;
    }
    return all;
}

const SLOT_TAGS = new Set(I18n.SLOT_TAGS);
const VOID_TAGS = new Set(['BR', 'HR', 'IMG', 'INPUT', 'META', 'LINK']);
const PROBES = [{ text: 'Xq' }, { text: '7' }, { slot: true }];
const MAX_HOLES = 4;

/**
 * A literal as the binder would meet it: a list of sentences, each a list of
 * {text} | {hole} | {slot} tokens. Inline elements are one slot each and their inside is a
 * sentence of its own; any other element ends the sentence.
 */
function sentencesOf(text) {
    const sentences = [];
    const stack = [[]];
    const close = () => { const done = stack.pop(); if (done && done.length) sentences.push(done); };
    const tokens = text.replace(/<!--[\s\S]*?-->/g, '').split(/(<\/?[a-zA-Z][^>]*>)/);
    for (const token of tokens) {
        const tag = /^<(\/?)([a-zA-Z][\w-]*)([^>]*)>$/.exec(token);
        if (!tag) {
            token.split(HOLE).forEach((part, i) => {
                const current = stack[stack.length - 1];
                if (i) current.push({ hole: true });
                if (part) current.push({ text: part.replace(/&nbsp;/g, ' ') });
            });
            continue;
        }
        const name = tag[2].toUpperCase();
        const closing = tag[1] === '/';
        const selfClosed = VOID_TAGS.has(name) || /\/\s*$/.test(tag[3]);
        if (SLOT_TAGS.has(name)) {
            if (closing) { if (stack.length > 1) close(); continue; }
            stack[stack.length - 1].push({ slot: true });
            if (!selfClosed) stack.push([]);
        } else {
            // A block: what is open ends here, and what follows starts afresh.
            close();
            stack.push([]);
        }
    }
    while (stack.length) close();
    return sentences;
}

const lettered = (s) => /[A-Za-z]{2}/.test(s);

function nodesCovered(nodes, translator) {
    const skeleton = (list) => { let n = 0; return list.map((t) => (t.slot ? '{' + (n++) + '}' : t.text)).join(''); };
    const found = (list) => translator.skeleton(skeleton(list), true) != null;
    if (!nodes.some((t) => !t.slot && lettered(t.text))) return true;
    // As the binder: the whole run, then with leading and trailing elements left out.
    const blank = (t) => t.slot || !t.text.trim();
    let lead = 0;
    let trail = 0;
    while (lead < nodes.length && blank(nodes[lead])) lead++;
    while (trail < nodes.length - lead && blank(nodes[nodes.length - 1 - trail])) trail++;
    for (let from = 0; from <= lead; from++) {
        for (let back = 0; back <= trail; back++) {
            const run = nodes.slice(from, nodes.length - back);
            if (run.length && found(run)) return true;
        }
    }
    // The binder's last resort: each text between elements on its own.
    const texts = nodes.filter((t) => !t.slot && /\p{L}{2}/u.test(t.text) && !/^\s*Xq\s*$/.test(t.text));
    return texts.length > 0 && texts.every((t) => translator.text(t.text, true) != null);
}

/** Whether the translator would translate this sentence, for some reading of its ${...} holes. */
function sentenceCovered(sentence, translator) {
    const holes = sentence.filter((t) => t.hole).length;
    if (holes > MAX_HOLES) return false;
    const choices = Math.pow(PROBES.length, holes);
    for (let pick = 0; pick < choices; pick++) {
        let rest = pick;
        const nodes = [];
        for (const token of sentence) {
            let t = token;
            if (token.hole) { t = PROBES[rest % PROBES.length]; rest = Math.floor(rest / PROBES.length); }
            const last = nodes[nodes.length - 1];
            if (t.slot) nodes.push({ slot: true });
            else if (last && !last.slot) last.text += t.text;
            else nodes.push({ text: t.text });
        }
        if (nodesCovered(nodes, translator)) return true;
    }
    return false;
}

const describe = (sentence) => {
    let n = 0;
    return collapse(sentence.map((t) => (t.slot ? '{' + (n++) + '}' : t.hole ? '${}' : t.text)).join(''));
};

const haystackOf = (entries) => Object.keys(entries).map((k) => collapse(k.replace(/\{[^}]*\}/g, HOLE)).toLowerCase()).join('\n');

// i18n-not-display.txt and any i18n-not-display.*.txt beside it: one string per line, # for comments.
const notDisplay = () => new Set(
    fs.readdirSync(__dirname).filter((n) => /^i18n-not-display(\..+)?\.txt$/.test(n))
        .flatMap((n) => fs.readFileSync(path.join(__dirname, n), 'utf8').split('\n'))
        .map((l) => l.trim()).filter((l) => l && !l.startsWith('#')).map((l) => l.toLowerCase()),
);

/** [{file, line, fragment, loose}] for a game file, optionally only lines from..to. */
function uncovered(file, { translator, haystack, allow, from = 1, to = Infinity }) {
    const source = fs.readFileSync(path.join(GAME, file), 'utf8');
    const isDefinitions = file.endsWith('Definitions.js');
    const literals = file.endsWith('.html')
        ? [{ text: source.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>|<head[\s\S]*?<\/head>/g, ''), line: 1, keyBefore: null, isKey: false }]
        : extractLiterals(source);
    const out = [];
    const seen = new Set();
    for (const literal of literals) {
        if (literal.line < from || literal.line > to) continue;
        const display = DISPLAY_KEYS.has(literal.keyBefore) || (isDefinitions && literal.isKey);
        const wanted = new Set(fragmentsOf(literal, { display }).map((f) => f.toLowerCase()));
        if (!wanted.size) continue;
        for (const sentence of sentencesOf(literal.text)) {
            const pieces = sentence.filter((t) => t.text != null).map((t) => collapse(t.text).toLowerCase()).filter(Boolean);
            const shown = pieces.filter((p) => wanted.has(p) && !allow.has(p));
            if (!shown.length) continue;
            const fragment = describe(sentence);
            const id = fragment.toLowerCase();
            if (seen.has(id) || allow.has(id)) continue;
            seen.add(id);
            if (sentenceCovered(sentence, translator)) continue;
            out.push({ file, line: literal.line, fragment, loose: shown.every((p) => haystack.includes(p)) });
        }
    }
    return out;
}

function main(argv) {
    const arg = (name) => { const at = argv.indexOf(name); return at >= 0 ? argv[at + 1] : null; };
    const only = arg('--file');
    const [from, to] = (arg('--lines') || '').split('-').map(Number);
    const entries = loadDictionaries();
    const translator = I18n.createTranslator({ entries });
    const haystack = haystackOf(entries);
    const allow = notDisplay();
    const files = only ? FILES.filter((f) => f.endsWith(only)) : FILES;
    if (!files.length) { console.error('no such game file: ' + only); return; }
    const all = [];
    for (const file of files) {
        const found = uncovered(file, { translator, haystack, allow, from: from || 1, to: to || Infinity });
        all.push(...found);
        if (!argv.includes('--json')) for (const f of found) console.log(`${f.file}:${f.line}: ${f.loose ? 'LOOSE ' : ''}${f.fragment}`);
    }
    if (argv.includes('--json')) console.log(JSON.stringify(all, null, 1));
    else console.log(`\n${all.length} uncovered (${all.filter((f) => f.loose).length} of them loose)`);
}

module.exports = { extractLiterals, fragmentsOf, sentencesOf, sentenceCovered, uncovered, loadDictionaries, haystackOf, FILES, HOLE };
if (require.main === module) main(process.argv.slice(2));
