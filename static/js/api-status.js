/* Monitor the actual API; sample replies do not imply backend availability. */
(() => {
  'use strict';
  const config = window.CHAT_CONFIG || {};
  const status = document.querySelector('.connection-status');
  const label = document.getElementById('connection-label');
  let controller = null;
  let generation = 0;
  let timer;

  function show(online) {
    const state = online ? 'online' : 'offline';
    // Update only on a change so screen readers do not repeat every poll.
    if (status.dataset.state !== state) {
      status.dataset.state = state;
      label.textContent = online ? 'Online' : 'Offline';
    }
  }

  async function check() {
    clearTimeout(timer);
    const current = ++generation;
    if (controller) controller.abort();
    const request = new AbortController();
    controller = request;
    const timeout = setTimeout(() => request.abort(), config.healthTimeoutMs || 4000);
    try {
      const response = await fetch(config.healthEndpoint || '/health', {
        cache: 'no-store', credentials: 'same-origin',
        headers: { Accept: 'application/json' }, signal: request.signal
      });
      if (!response.ok) throw new Error('unavailable');
      const data = await response.json();
      if (current === generation) show(data.status === 'ok');
    } catch (_) {
      if (current === generation) show(false);
    } finally {
      clearTimeout(timeout);
      if (current === generation) {
        controller = null;
        timer = setTimeout(check, config.healthPollMs || 10000);
      }
    }
  }

  window.addEventListener('online', check);
  window.addEventListener('offline', check);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) check(); });
  window.addEventListener('pagehide', () => {
    generation++;
    clearTimeout(timer);
    if (controller) controller.abort();
  });
  window.addEventListener('pageshow', check);
  check();
})();
