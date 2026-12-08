# Tamaweb patches

The `Tamaweb/` submodule is never edited. `app/build.gradle.kts` task `syncTamaweb` copies it to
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
