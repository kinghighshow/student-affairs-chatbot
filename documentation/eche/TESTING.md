# UI and FAQ validation — 11 December 2026

I reran these checks against the current Desktop project.

| Check | Result | Scope |
|---|---:|---|
| Node unit tests | 22 passed | Schema handling, source allowlist, escalation override |
| Python service tests | 7 passed | Local FAQ matching and HTTP validation |
| Browser regression checks | 16 passed | Mocked API, retry, cancellation, dialogs, safe rendering, keyboard and responsive layout |
| Fresh live capture checks | 7 passed | Real FAQ response, health, copy, advisor dialog, fixed footer, mobile padding and offline simulation |
| Focused Stop checks | 4 passed | Partial response preservation, abort, next response and hidden hints |
| Focused health checks | 4 passed | Both preview ports, stale config/browser flag and actual HTTP failure |

Evidence: `browser-results/ui-test-results.json`, `screenshots/capture-results.json`. Focused scripts are saved in `tests/ui/stop-check.cjs` and `tests/ui/health-both.cjs`.

```sh
node --test tests/ui/chat-core.test.cjs
python3 -m unittest tests/test_faq_service.py
# Requires Playwright and its Chromium browser:
node tests/ui/browser.test.cjs
```

The browser runner also accepts PLAYWRIGHT_MODULE and CHROME_PATH for an installed runtime. The focused scripts accept these environment variables and use the local preview on port 8010 (health also checks 8011).

Desktop capture: 1440×1024. Mobile capture: 393×852, Chrome viewport emulation. Browser regression also checked 320px width. Current images are under `screenshots/`; offline was simulated by intercepting /health with HTTP 503. The screenshots show a functioning local FAQ baseline, not a trained model.

I did not measure classifier accuracy, F1 or distress recall. Safari, assistive technology, real-device clipboard over HTTPS and production deployment remain manual/team checks. Copy was tested in a desktop secure localhost context; a phone using HTTP may deny clipboard access.
