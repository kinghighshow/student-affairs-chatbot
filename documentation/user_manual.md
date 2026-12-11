# User manual — current UI preview

UI supplement by Echezona Oji, 11 December 2026. Antonio retains ownership of final team documentation.

1. Start `python3 preview_ui.py` from the project folder and open http://127.0.0.1:8010/ .
2. Check Online. It reports whether the local API responds to its health check.
3. Select a suggested question or type a question. Enter sends; Shift+Enter adds a line.
4. Thinking dots appear while waiting, then the answer appears gradually. Stop cancels waiting or stops the reveal.
5. Use Copy under an answer. Copied confirms success. HTTP phone pages may deny clipboard access.
6. Hover or focus a message bubble to see its time. Scroll within the conversation; the composer stays in place.
7. Follow source links to verify dated FAQ information. Use Talk to an advisor to open the college’s support website.
8. If a request fails, use Try again. New Chat clears the page’s conversation; refreshing also resets it.

The preview matches questions to Winter 2024 FAQs. It cannot access accounts or guarantee current policies. It does not use the team’s trained model yet. Do not enter student IDs, passwords or financial details. The advisor action does not send the chat or book an appointment.

For mobile, start `python3 preview_ui.py --host 0.0.0.0 --port 8011` and open `http://<laptop-LAN-IP>:8011/` on the same Wi-Fi. Keep the server running.
