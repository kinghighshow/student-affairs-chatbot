# Chat UI integration contract

Owner: Echezona Oji (client). Backend integration: Sultan.

This contract is implemented by the UI and local `preview_ui.py` FAQ service. The checked-out `src/api.py` and `src/chatbot.py` remain placeholders for Sultan’s trained pipeline. Browser regression tests use intercepted responses; separate service tests and live captures exercise the local FAQ baseline.

## Serving the page

Serve `static/index.html` at `/` or `/static/index.html`. If serving at `/`, also expose `/css/style.css`, `/js/config.js`, and `/js/chat.js`, or redirect `/` to `/static/index.html` using Flask's built-in static route. The relative assets work at either base path.

`static/js/config.js` contains the same-origin `/chat` endpoint, 20-second timeout and default advisor website. Never place credentials or API keys in these files.

## Request

`POST /chat` with `Content-Type: application/json`:

```json
{"message":"How can I pay my tuition fees?"}
```

The client trims input and limits it to 2,000 characters. The backend must independently enforce the length and JSON schema. Only the current message is sent. History stays in page memory and is not sent as conversational context. The backend should return 4xx for invalid requests and 5xx when it cannot safely produce a response.

## Successful FAQ response

```json
{
  "reply": "Plain-text answer grounded in the FAQ.",
  "escalate": false,
  "sources": [
    {
      "title": "Student Fees FAQ, Winter 2024",
      "page": "1",
      "url": "https://www.conestogac.on.ca/admissions/tuitionfee/payment.jsp"
    }
  ]
}
```

`reply` must be non-empty for ordinary answers. `escalate` must be a JSON boolean, not a string or an omitted field. `sources` may be omitted or an array. Sources should come from John's `faq_kb.csv` (`source_document`, `source_page`, `source_url`). The backend should replace literal `\\n` in CSV answers with actual newlines. Never imply that a current account balance or payment status was retrieved.

The client renders text with `textContent`. Official HTTPS URLs under `conestogac.on.ca` and its subdomains, and college `mailto:` addresses without query parameters, become source links. Exact HTTPS hosts `www.ontario.ca` and `www.csnpe-nslsc.canada.ca` are also approved for the existing FAQ sources. Other URLs remain non-clickable labels. Agree any additional allowlist with the team before extending it.

## Escalation response

```json
{
  "reply": "",
  "escalate": true,
  "sources": [],
  "advisor_url": "https://studentsuccess.conestogac.on.ca/"
}
```

Sultan's backend must run Antonio's distress keywords and trained classifier before FAQ answer selection. The UI does not classify distress. When `escalate` is true, the client suppresses the supplied answer and sources, displays a fixed supportive message and a persistent advisor banner. It uses an approved advisor URL or the configured default.

The advisor dialog explains that this opens an external site, does not send the chat, and does not book an appointment. The default is the verified Student Success website, which links to the college's portal, not an invented direct booking URL. Source checked 11 December 2026: https://studentsuccess.conestogac.on.ca/ .

## Errors and concurrency

Non-2xx responses, invalid JSON or invalid response fields show a retry panel. Timeouts abort after 20 seconds. The previous user message remains in history, and retry does not duplicate it. The client changes Send to Stop while awaiting or revealing a response. Stop aborts the request or reveal, retains partial text and restores Send. Starting a new conversation aborts the pending request and prevents a late response from appearing in the new conversation.

The frontend never silently substitutes demo replies after a backend failure. Demo mode is explicitly selected with `?demo=1`, is clearly labelled, and sends no `/chat` requests.

## Integration acceptance check

1. Implement the backend response schema above and serve the UI.
2. Open the live URL without `?demo=1`.
3. Confirm a FAQ question displays its real answer and source.
4. Confirm a backend escalation suppresses any FAQ content.
5. Confirm the advisor link opens the intended college page.
6. Simulate an unavailable server and verify retry.
7. Run Antonio's end-to-end test set against the integrated model. UI test passes are not classifier accuracy or safety-recall measurements.

## Health and display behavior

`GET /health` returns HTTP 200 with `{"status":"ok","mode":"local_faq"}` for the preview. The client polls every 10 seconds with a 4-second timeout. Failed or invalid health responses show Offline; a successful response shows Online. This indicates service availability, not trained-model capability.

Replies appear progressively after Thinking dots. Stop and New Chat guard against late responses. Sources and Copy appear after the reveal; timestamps appear on bubble hover/focus. Reduced motion skips animations. Clipboard failures are handled explicitly.
