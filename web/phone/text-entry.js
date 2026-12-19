// Text entry on the front screen. The rear has no keyboard, so when a text field in the game takes
// focus (Tamaweb's App.displayPrompt focuses its input) the field's request goes to the app, the
// phone's front screen shows a box, and the typed text comes back through PhoneWorld.onTextResult.
(() => {
    const MAX_PROMPT = 120;
    const HINT = 'Type on the front screen';
    // In the app's language once i18n.js has its dictionary (PhoneWorld.t); English until then and in tests.
    const hint = () => (typeof PhoneWorld !== 'undefined' && typeof PhoneWorld.t === 'function' ? PhoneWorld.t(HINT) : HINT);
    const NON_TEXT_TYPES = ['file', 'color', 'checkbox', 'radio', 'range', 'button', 'submit', 'reset', 'image', 'hidden'];

    function isTextField(el) {
        if (!el || typeof el.tagName !== 'string') return false;
        const tag = el.tagName.toUpperCase();
        if (tag === 'TEXTAREA') return true;
        if (tag !== 'INPUT') return false;
        const type = (el.getAttribute('type') || 'text').toLowerCase();
        return !NON_TEXT_TYPES.includes(type);
    }

    function promptText(html) {
        const plain = String(html == null ? '' : html).replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
        return plain.slice(0, MAX_PROMPT);
    }

    function buildRequest(id, field, promptHtml) {
        const type = (field.getAttribute('type') || 'text').toLowerCase();
        const max = parseInt(field.getAttribute('maxlength'), 10);
        return {
            id,
            prompt: promptText(promptHtml),
            value: String(field.value == null ? '' : field.value),
            placeholder: String(field.getAttribute('placeholder') || ''),
            kind: type === 'number' ? 'number' : 'text',
            maxLength: Number.isFinite(max) && max > 0 ? max : 0,
        };
    }

    function fire(field, type) {
        const make = typeof Event === 'function' ? (t) => new Event(t, { bubbles: true }) : (t) => ({ type: t });
        field.dispatchEvent(make(type));
    }

    // state: {id, field}. Returns whether the result was applied.
    function applyResult(state, result) {
        if (!state || !result || result.id !== state.id) return false;
        const field = state.field;
        if (!field || !field.isConnected) return false;
        const prompt = field.closest('.prompt');
        const buttons = prompt ? Array.from(prompt.querySelectorAll('button')) : [];
        if (result.ok) {
            field.value = String(result.text == null ? '' : result.text);
            fire(field, 'input');
            fire(field, 'change');
            const confirm = buttons.find((b) => !b.classList.contains('back-btn'));
            if (confirm) confirm.click();
            else if (field.blur) field.blur();
        } else {
            const back = buttons.find((b) => b.classList.contains('back-btn'));
            if (back) back.click();
            else if (field.blur) field.blur();
        }
        return true;
    }

    function promptHtmlOf(field) {
        const p = field.closest && field.closest('.prompt');
        const label = p && p.querySelector ? p.querySelector('.surface-stylized') : null;
        return label ? label.innerHTML : '';
    }

    // defer: runs the sending a moment later. The game adds a prompt and focuses its field in one
    // go, and i18n.js translates the prompt just after that (its observer); the request must read
    // the prompt once that is done, or the front screen would show it in English.
    function createController({ send, cancel, defer = (fn) => fn() }) {
        let seq = 0;
        let current = null;
        return {
            focusin(field) {
                if (!isTextField(field)) return;
                // Our own blur and the game's refocus can fire focusin again while the box is still up.
                if (current && current.field === field) return;
                const id = 't' + Date.now().toString(36) + '-' + (++seq);
                const req = buildRequest(id, field, '');
                current = { id, field };
                defer(() => {
                    if (!current || current.id !== id) return;
                    req.prompt = promptText(promptHtmlOf(field));
                    send(req);
                });
                try { field.placeholder = hint(); } catch (e) { /* read-only placeholder is harmless */ }
                // Without this the WebView tries to raise a keyboard on the rear.
                if (field.blur) field.blur();
            },
            result(result) {
                const state = current;
                const ok = applyResult(state, result);
                if (ok) current = null;
                return ok;
            },
            // Called when the game's DOM changes: a field that left the page closes the front box.
            check() {
                if (current && !current.field.isConnected) {
                    const id = current.id;
                    current = null;
                    cancel(id);
                }
            },
        };
    }

    const api = { MAX_PROMPT, HINT, isTextField, promptText, buildRequest, applyResult, createController };
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    else {
        window.TextEntry = api;
        window.PhoneWorld = window.PhoneWorld || {};
        const bridge = () => window.AndroidPhone;
        const controller = createController({
            send: (r) => { const b = bridge(); if (b && b.requestText) b.requestText(JSON.stringify(r)); },
            cancel: (id) => { const b = bridge(); if (b && b.cancelText) b.cancelText(id); },
            defer: (fn) => (typeof queueMicrotask === 'function' ? queueMicrotask(fn) : setTimeout(fn, 0)),
        });
        document.addEventListener('focusin', (e) => controller.focusin(e.target), true);
        if (typeof MutationObserver === 'function') {
            new MutationObserver(() => controller.check()).observe(document.documentElement, { childList: true, subtree: true });
        }
        PhoneWorld.onTextResult = (r) => controller.result(r);
    }
})();
