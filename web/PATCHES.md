# Tamaweb patches

`Tamaweb/` is vendored into this repo as a normal folder and is edited directly (it is our internal source; upstream updates are not tracked). `app/build.gradle.kts` task `syncTamaweb` copies it to
`build/generated/tamaweb/assets/tamaweb/` and rewrites `index.html` with `TamawebIndexPatch`
(`buildSrc/`), then copies `web/phone/` to `assets/phone/`.

## Excluded from the copy
`blog/`, `creator/`, `growth-chart/`, `scripts/`, `.github/`, `.vscode/`, `.git*`, `*.pdn`,
`service-worker.js`, `manifest.webmanifest`, `googlef*.html`, `android-icon-*`, `apple-icon*`,
`ms-icon-*`, `favicon*`, `maskable_icon_*`, `splash-*`, `browserconfig.xml`.
`LICENSE` and `TERMS_OF_USE.md` are kept.

## index.html rewrites
- Removed: Google tag, Sentry and RudderStack blocks; manifest and icon `<link>`s.
- Injected: `../phone/boot.js` (analytics stubs) before the first `resources/` script;
  `../phone/rear.css` after `styles.css`; each of `PHONE_SCRIPTS` (in order, `phone-world.js` last)
  after `src/Main.js`.
- Every anchor must be found, otherwise the build fails (`IllegalStateException`), so a Tamaweb
  update that moves them cannot silently ship trackers.

## Telemetry and network
- `boot.js` wraps `window.fetch`: only same-origin and `REAR_FETCH_ALLOWLIST`
  (`https://script.google.com`, Tamaweb's `App.apiService` online pet features) pass; anything else
  is a rejected promise. Task 5's WebView mirrors this list.
- `boot.js` sets `navigator.serviceWorker` to `undefined`, so `handleServiceWorker` returns early.
- `no-telemetry.js` (first of `PHONE_SCRIPTS`) no-ops `App.sendAnalytics`, `App.sendErrorLog`,
  `App.sendFeedback`.
- A buildSrc test fails if the patched `index.html` has any http(s) URL in `src`/`href`.

## Save backup (Task 7)
- `boot.js` restores the pet from `AndroidPhone.loadBackup()` whenever `localStorage.pet` is missing (every page load, not only the first), then reloads once. A `reset` marker is never restored.
- `backup.js` (after `geometry.js`) saves every 5 min and when hidden; it wraps `Storage.removeItem('pet')`/`clear()` to leave a reset marker so a deliberate reset sticks.

## Notifications (Task 11)
- `notice-machine.js` (pure state machine) and `notice-world.js` (envelope, walk, ring, letter) are injected after `notices.js`, before `phone-world.js`. Notice text is rendered only via textContent.
