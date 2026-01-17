# SOW 039 – Eliminate `$%7BiconPath%7D` Icon Requests

## Background
Playwright diagnostics still show the page requesting `http://10.0.0.24:4004/$%7BiconPath%7D` (initiator type: `img`). The DOM no longer retains `${iconPath}`, but the request fires during page bootstrap—likely when the edit popup’s icon gallery is first rendered via an HTML string. Because the markup uses `innerHTML` with a template literal, the browser parses the string before we have a chance to rewrite it, so the placeholder URL is fetched once and returns 404.

## Goal
Generate the icon gallery elements without ever emitting `${iconPath}` into the DOM or a request. Build the gallery via DOM APIs (or templates evaluated before insertion) so all `src` attributes are actual file paths from the start.

## Scope
- `frontend/public/tech-tree.html` (edit popup rendering code)
- Any helper that creates icon options (`getIconGalleryHTML`, `generateFormFields`, etc.)

## Deliverables
1. Replace the HTML string returned by `getIconGalleryHTML()` with DOM construction that sets `img.src = iconPath` programmatically. Alternatively, build the string using `document.createElement('template')` and set attributes via JS before inserting into the DOM.
2. Ensure the icon gallery rebuild path (when refreshing data or switching card type) uses the same safe helper.
3. Guard against legacy data containing `${iconPath}` by stripping it before assigning to `data.icon`.
4. Add a lightweight console debug (under `__DEV_LOGS__`) that logs if any icon URL still contains `${`.

## Testing & Verification
- Run `node codexoptimisations/runtime-diagnostic-test.cjs`; confirm the network section no longer lists `$%7BiconPath%7D` and there are zero 404s.
- Manually open the edit popup and verify the icon gallery renders correctly with all images.
- Optional: add a unit or integration test that asserts no `[src]` attribute contains `${` after the gallery renders.

## Guardrails
- Keep existing styling and icon order intact.
- Do not regress selection/highlighting logic or the `selectIcon` handler.
- Avoid introducing frameworks; use plain DOM APIs.
- Ensure fallback data (useFallbackData) still sets default icons correctly.

## Reporting
Provide a short completion note summarizing:
- The new gallery construction approach.
- Evidence from the updated Playwright diagnostic (absence of `$%7BiconPath%7D`).
- Manual confirmation that icon selection still works.
