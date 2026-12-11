/* Shared, testable response validation. */
(function(root) {
'use strict';
  // Link destinations are restricted to college and FAQ-linked government services.
  function safeUrl(value) {
    if (typeof value !== 'string') return null;
    try {
      const url = new URL(value);
      if (url.protocol === 'https:' && (url.hostname === 'conestogac.on.ca' || url.hostname.endsWith('.conestogac.on.ca') || ['www.ontario.ca', 'www.csnpe-nslsc.canada.ca'].includes(url.hostname))) return url.href;
      if (url.protocol === 'mailto:' && /^[a-z0-9._+-]+@conestogac\.on\.ca$/i.test(url.pathname) && !url.search) return url.href;
    } catch (_) { /* Treat malformed links as plain source labels. */ }
    return null;
  }

  function normaliseResponse(data, advisorUrl) {
    if (!data || typeof data !== 'object' || typeof data.escalate !== 'boolean') throw new Error('invalid-response');
    if (!data.escalate && (typeof data.reply !== 'string' || !data.reply.trim())) throw new Error('invalid-response');
    if (data.sources !== undefined && !Array.isArray(data.sources)) throw new Error('invalid-response');
    // A positive escalation suppresses FAQ content even if a backend sends both.
    return {
      reply: data.escalate ? 'Thank you for reaching out. You deserve support. A Student Success Advisor can help you work through your next step.' : data.reply,
      escalate: data.escalate,
      sources: data.escalate ? [] : (data.sources || []).filter(s => s && typeof s.title === 'string'),
      advisorUrl: safeUrl(data.advisor_url) || safeUrl(advisorUrl)
    };
  }


const api = Object.freeze({ safeUrl, normaliseResponse });
if (typeof module !== 'undefined' && module.exports) module.exports = api;
else root.ChatCore = api;
})(typeof window !== 'undefined' ? window : globalThis);
