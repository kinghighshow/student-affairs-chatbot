/* Integration settings for Eche's interface. No API keys belong in the browser. */
window.CHAT_CONFIG = Object.freeze({
  endpoint: '/chat',
  healthEndpoint: '/health',
  healthPollMs: 10000,
  healthTimeoutMs: 4000,
  advisorUrl: 'https://studentsuccess.conestogac.on.ca/',
  timeoutMs: 20000
});
