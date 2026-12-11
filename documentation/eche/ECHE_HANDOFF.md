# Echezona Oji — UI handoff

Updated 11 December 2026 · CSCN8010

I implemented the Figma-based Student AI Support interface in the Desktop project. I connected it to a working local FAQ service and updated the desktop and mobile screenshots after checking the current interactions.

## Completed work

- I matched the black sidebar, white canvas, cream bubbles and gold accents, using local Figma assets and fonts.
- I kept the composer and footer fixed while the conversation scrolls. Mobile bubbles use wider available space and equal 24px top/bottom padding.
- I added API-driven Online/Offline status, a pulsing dot, Thinking dots, fast progressive answers, Stop, Copy confirmation and grey timestamps on bubble hover/focus.
- I added smooth suggestion hover states and slide-in/out dialogs, with reduced-motion support.
- I preserved source links, retry without duplicate questions, safe plain-text rendering, keyboard entry and advisor access.
- I connected the preview to 25 Winter 2024 FAQ entries with lexical matching and conservative fallback. This is a baseline, not the trained model.

## Run locally

From the project directory:

```sh
python3 preview_ui.py
```

Open http://127.0.0.1:8010/ . For a phone on the same Wi-Fi:

```sh
python3 preview_ui.py --host 0.0.0.0 --port 8011
```

Use `http://<your-laptop-LAN-IP>:8011/` on the phone. The IP can change. The server must remain running. Both views check their own same-origin `/health`; browser network flags alone do not decide availability.

## Evidence and images

I reran 22 Node unit tests, 7 Python FAQ-service tests and 16 mocked browser checks. Fresh live checks verified answers/sources, copy, advisor dialog, mobile sizing, footer stability and offline state. See [TESTING.md](TESTING.md).

Current images are actual Chrome captures, not design illustrations:

- [Desktop welcome](screenshots/desktop-welcome.png)
- [Desktop answer](screenshots/desktop-answer.png)
- [Mobile welcome](screenshots/mobile-welcome.png)
- [Mobile answer](screenshots/mobile-answer.png)
- [Desktop advisor](screenshots/desktop-advisor.png)
- [Mobile advisor](screenshots/mobile-advisor.png)
- [Offline scenario](screenshots/mobile-offline.png) — health endpoint intercepted with HTTP 503.

The root desktop-mockup.png and phone-mockup.png now mirror the current welcome captures. Older figma-browser-results images are historical; use screenshots/ for presentations. The six-slide presentation was refreshed with these images, current results and the planned architecture clearly labelled.

## Integration boundaries

The team’s Flask, DistilBERT and PyTorch pipeline remains planned. Local keyword routing is not a validated distress classifier. These UI results do not measure accuracy, F1 or distress recall. FAQ policies are dated; students should confirm current information with the college. The service cannot access student accounts.

Remaining work: trained model integration/evaluation, production hosting with HTTPS, Safari and screen-reader review. Clipboard access may be blocked on an HTTP phone URL; the UI reports failure. The advisor link opens a website; it does not transmit the conversation or book an appointment.

## Key files

`static/index.html`, `static/css/style.css`, `static/js/chat.js`, `static/js/chat-core.js`, `static/js/api-status.js`, `static/js/config.js`, `preview_ui.py`, `src/faq_service.py`.

I prepared the interface, screenshots and documentation for team review and integration.
