/* Echezona Oji, CSCN8010: responsive chat client. Backend owns all predictions. */
(() => {
  'use strict';
  const config = window.CHAT_CONFIG;
  const demo = new URLSearchParams(location.search).get('demo') === '1';
  const $ = (id) => document.getElementById(id);
  const log = $('chat-log');
  const input = $('message');
  const welcome = $('welcome');
  const typing = document.createElement('div');
  typing.className = 'typing-indicator';
  typing.hidden = true;
  typing.setAttribute('aria-hidden', 'true');
  typing.innerHTML = '<span class="typing-avatar"><img src="assets/figma/sparkle.svg" alt=""></span><span class="typing-bubble"><span>Thinking</span><span class="typing-dots"><i></i><i></i><i></i></span></span>';

  const modalAnimations = new WeakMap();
  const closingModals = new WeakSet();
  const reducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

  function openDialog(dialog) {
    if (dialog.open) return;
    dialog.showModal();
    if (reducedMotion()) return;
    dialog.classList.add('modal-opening');
    const animation = dialog.animate([
      { transform: 'translateY(48px)', opacity: 0 },
      { transform: 'translateY(0)', opacity: 1 }
    ], { duration: 280, easing: 'cubic-bezier(.22,1,.36,1)' });
    modalAnimations.set(dialog, animation);
    animation.finished.catch(() => {}).finally(() => dialog.classList.remove('modal-opening'));
  }

  async function closeDialog(dialog, afterClose) {
    if (!dialog.open || closingModals.has(dialog)) return;
    closingModals.add(dialog);
    const style = getComputedStyle(dialog);
    const from = { transform: style.transform, opacity: style.opacity };
    modalAnimations.get(dialog)?.cancel();
    if (!reducedMotion()) {
      dialog.classList.add('modal-closing');
      const animation = dialog.animate([
        from, { transform: 'translateY(48px)', opacity: 0 }
      ], { duration: 220, easing: 'cubic-bezier(.4,0,1,1)', fill: 'forwards' });
      modalAnimations.set(dialog, animation);
      await animation.finished.catch(() => {});
    }
    dialog.close();
    modalAnimations.get(dialog)?.cancel();
    dialog.classList.remove('modal-opening', 'modal-closing');
    closingModals.delete(dialog);
    if (afterClose) afterClose();
  }

  document.querySelectorAll('dialog').forEach(dialog => {
    dialog.addEventListener('cancel', event => {
      event.preventDefault();
      closeDialog(dialog);
    });
  });

  let pending = false;
  let lastFailed = null;
  let controller = null;
  let generation = 0;

  const { safeUrl } = window.ChatCore;
  const normaliseResponse = data => window.ChatCore.normaliseResponse(data, config.advisorUrl);

  function appendMessage(role, text, sources = [], progressive = false) {
    welcome.hidden = true;
    document.body.classList.add('has-messages');
    $('conversation-title').textContent = 'Your Conversation';
    $('conversation-icon').src = 'assets/figma/active-chat.svg';
    input.placeholder = 'Start typing...';
    document.querySelector('.advisor-icon').src = 'assets/figma/send.svg';
    const article = document.createElement('article');
    article.className = `message ${role}`;
    if (progressive) article.setAttribute('aria-busy', 'true');
    const label = document.createElement('p');
    label.className = 'message-label';
    label.textContent = role === 'user' ? 'You' : 'Student support';
    const bubble = document.createElement('div');
    bubble.className = 'bubble';
    const timestamp = new Date();
    const timeLabel = timestamp.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
    bubble.dataset.time = timeLabel;
    bubble.tabIndex = 0;
    bubble.setAttribute('aria-description', `${role === 'user' ? 'Sent' : 'Received'} at ${timeLabel}`);

    bubble.textContent = progressive ? '' : text; // Never execute HTML from a user or the API.
    if (progressive) bubble.setAttribute('aria-hidden', 'true');
    if (role === 'assistant') {
      const avatar = document.createElement('div');
      avatar.className = 'assistant-avatar';
      const icon = document.createElement('img');
      icon.src = 'assets/figma/sparkle.svg'; icon.alt = '';
      avatar.setAttribute('aria-hidden', 'true'); avatar.append(icon);
      article.append(avatar);
    }
    article.append(label, bubble);
    for (const source of sources) {
      const url = safeUrl(source.url);
      const chip = document.createElement(url ? 'a' : 'span');
      chip.className = 'source-chip';
      chip.hidden = progressive;
      chip.textContent = `Source: ${source.title}${source.page ? ` · p. ${source.page}` : ''}${url ? ' ↗' : ''}`;
      if (url) { chip.href = url; chip.target = '_blank'; chip.rel = 'noopener noreferrer'; }
      article.append(chip);
    }
    if (sources.length) {
      const context = document.createElement('p');
      context.className = 'source-context';
      context.hidden = progressive;
      context.textContent = 'FAQ material may be out of date. Confirm current information with the college.';
      article.append(context);
    }
    if (role === 'assistant') {
      const actions = document.createElement('div');
      actions.className = 'response-actions';
      actions.hidden = progressive;
      const copy = document.createElement('button');
      copy.type = 'button';
      copy.className = 'copy-response';
      copy.textContent = 'Copy';
      copy.setAttribute('aria-label', 'Copy response');
      copy.title = 'Copy response';
      const feedback = document.createElement('span');
      feedback.className = 'sr-only';
      feedback.setAttribute('role', 'status');
      let resetCopy;
      copy.addEventListener('click', async () => {
        if (copy.disabled) return;
        copy.disabled = true;
        clearTimeout(resetCopy);
        try {
          await navigator.clipboard.writeText(bubble.textContent);
          copy.textContent = 'Copied';
          copy.classList.add('copied');
          feedback.textContent = 'Response copied to clipboard.';
        } catch (_) {
          copy.textContent = 'Try copying again';
          feedback.textContent = 'Could not copy. Try again or select the response text manually.';
        } finally {
          copy.disabled = false;
          resetCopy = setTimeout(() => {
            copy.textContent = 'Copy';
            copy.classList.remove('copied');
            feedback.textContent = '';
          }, 2000);
        }
      });
      actions.append(copy, feedback);
      article.append(actions);
    }
    log.append(article);
    log.scrollTop = log.scrollHeight;
    return article;
  }

  function setBusy(value) {
    pending = value;
    $('send').disabled = false;
    $('send').type = value ? 'button' : 'submit';
    $('send').classList.toggle('is-stopping', value);
    $('send').setAttribute('aria-label', value ? 'Stop response' : 'Send message');
    $('send').title = value ? 'Stop response' : 'Send message';
    $('retry').disabled = value;
    document.querySelectorAll('[data-question], .demo-controls button').forEach(b => { b.disabled = value; });
    $('request-status').textContent = value ? 'The assistant is preparing a response.' : '';
    typing.hidden = !value;
    if (value) {
      log.append(typing);
      log.scrollTop = log.scrollHeight;
    }
  }

  function stopResponse() {
    if (!pending) return;
    generation += 1;
    if (controller) controller.abort();
    controller = null;
    lastFailed = null;
    const bubble = log.querySelector('.bubble.is-typing');
    if (bubble) {
      const article = bubble.closest('.message');
      bubble.classList.remove('is-typing');
      bubble.removeAttribute('aria-hidden');
      article.querySelectorAll('.source-chip, .source-context, .response-actions').forEach(el => { el.hidden = false; });
      const note = document.createElement('p');
      note.className = 'response-stopped';
      note.textContent = 'Response stopped.';
      article.append(note);
      article.setAttribute('aria-busy', 'false');
    }
    setBusy(false);
    $('request-status').textContent = 'Response stopped.';
    input.focus();
  }

  async function renderResponse(raw) {
    const data = normaliseResponse(raw);
    const currentGeneration = generation;
    typing.hidden = true;
    const progressive = !reducedMotion() && !data.escalate;
    const article = appendMessage('assistant', data.reply, data.sources, progressive);
    if (data.escalate) {
      $('advisor-link').href = data.advisorUrl;
      $('escalation-link').href = data.advisorUrl;
      openDialog($('escalation'));
    }
    if (!progressive) return;
    const bubble = article.querySelector('.bubble');
    // Reveal whole words in small batches, preserving spaces and line breaks.
    const chunks = data.reply.match(/\S+\s*|\s+/gu) || [data.reply];
    const duration = Math.min(1800, Math.max(250, chunks.length * 18));
    const textNode = document.createTextNode('');
    bubble.replaceChildren(textNode);
    let revealed = 0;
    const started = performance.now();
    bubble.classList.add('is-typing');
    $('request-status').textContent = 'The assistant is writing a response.';
    while (generation === currentGeneration && article.isConnected) {
      const followBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 60;
      const progress = Math.min(1, (performance.now() - started) / duration);
      const next = Math.min(chunks.length, Math.max(1, Math.ceil(chunks.length * progress)));
      if (next > revealed) {
        textNode.appendData(chunks.slice(revealed, next).join(''));
        revealed = next;
      }
      if (followBottom) log.scrollTop = log.scrollHeight;
      if (progress === 1) break;
      await new Promise(resolve => setTimeout(resolve, 30));
    }
    if (generation !== currentGeneration || !article.isConnected) return;
    const followBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 60;
    bubble.classList.remove('is-typing');
    bubble.removeAttribute('aria-hidden');
    article.querySelectorAll('.source-chip, .source-context, .response-actions').forEach(el => { el.hidden = false; });
    article.setAttribute('aria-busy', 'false');
    if (followBottom) log.scrollTop = log.scrollHeight;
  }

  function demoReply(text) {
    // Deliberately fixed UI examples, never a substitute for the distress classifier.
    if (!/tuition|pay|payment/i.test(text)) return { reply: 'This UI demo has one fixed tuition example. Use Show FAQ reply to view it, or Show advisor state to inspect the support flow. Live mode sends your question to the team API.', escalate: false, sources: [] };
    return { reply: 'Demo reply: the Winter 2024 FAQ describes payment through the Student Portal, online banking, and international payment providers. Please confirm current options with Student Fees. This example does not access your account.', escalate: false,
      sources: [{ title: 'Student Fees FAQ, Winter 2024', page: '1', url: 'https://www.conestogac.on.ca/admissions/tuitionfee/payment.jsp' }] };
  }

  async function sendMessage(text, retry = false) {
    text = text.trim();
    if (pending || !text || text.length > 2000) return;
    const thisGeneration = generation;
    lastFailed = null;
    $('error-panel').hidden = true;
    if (!retry) appendMessage('user', text);
    input.value = '';
    updateCount();
    setBusy(true);
    const typingStarted = performance.now();
    controller = new AbortController();
    const currentController = controller;
    let timer;
    try {
      let data;
      if (demo) {
        await new Promise(resolve => setTimeout(resolve, 450));
        data = demoReply(text);
      } else {
        timer = setTimeout(() => currentController.abort(), config.timeoutMs);
        const response = await fetch(config.endpoint, {
          method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: JSON.stringify({ message: text }), signal: currentController.signal,
          credentials: 'same-origin', cache: 'no-store'
        });
        if (!response.ok) throw new Error(`http-${response.status}`);
        data = await response.json();
      }
      // Avoid a blink for fast local replies; longer requests add no extra delay.
      const remaining = 350 - (performance.now() - typingStarted);
      if (remaining > 0 && generation === thisGeneration) {
        await new Promise(resolve => setTimeout(resolve, remaining));
      }
      if (generation !== thisGeneration) return;
      clearTimeout(timer);
      await renderResponse(data);
    } catch (error) {
      if (generation !== thisGeneration) return;
      lastFailed = text;
      $('error-message').textContent = error.name === 'AbortError'
        ? 'The response took too long. Try again, or use Talk to an advisor.'
        : 'We couldn’t retrieve an answer. Your question remains above. Try again, or use Talk to an advisor.';
      $('error-panel').hidden = false;
    } finally {
      clearTimeout(timer);
      if (generation === thisGeneration) { setBusy(false); controller = null; input.focus(); }
    }
  }

  function updateCount() { $('char-count').textContent = `${input.value.length} / 2000`; }
  function clearChat() {
    generation += 1;
    if (controller) controller.abort();
    controller = null;
    log.querySelectorAll('.message').forEach(el => el.remove());
    welcome.hidden = false;
    document.body.classList.remove('has-messages');
    $('conversation-title').textContent = 'No Conversation';
    $('conversation-icon').src = 'assets/figma/empty-chat.svg';
    input.placeholder = 'Ask your question...';
    document.querySelector('.advisor-icon').src = 'assets/figma/advisor.svg';
    if ($('escalation').open) $('escalation').close();
    $('error-panel').hidden = true;
    $('advisor-link').href = safeUrl(config.advisorUrl);
    lastFailed = null;
    setBusy(false);
    input.value = '';
    updateCount();
    closeDialog($('clear-dialog'), () => input.focus());
  }

  $('mode-banner').hidden = !demo;
  document.body.classList.toggle('is-demo', demo);
  $('advisor-link').href = safeUrl(config.advisorUrl);
  $('send').addEventListener('click', event => {
    if (pending) { event.preventDefault(); stopResponse(); }
  });
  $('chat-form').addEventListener('submit', e => { e.preventDefault(); sendMessage(input.value); });
  input.addEventListener('input', updateCount);
  input.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); sendMessage(input.value); }
  });
  document.querySelectorAll('[data-question]').forEach(b => b.addEventListener('click', () => {
    sendMessage(b.dataset.question);
  }));
  document.querySelectorAll('[data-advisor]').forEach(b => b.addEventListener('click', () => openDialog($('advisor-dialog'))));
  document.querySelectorAll('[data-close]').forEach(b => b.addEventListener('click', () => closeDialog(b.closest('dialog'))));
  $('privacy').addEventListener('click', () => openDialog($('privacy-dialog')));
  document.querySelectorAll('#clear-chat, [data-new-chat]').forEach(b => b.addEventListener('click', () => { if (welcome.hidden) openDialog($('clear-dialog')); else input.focus(); }));
  $('confirm-clear').addEventListener('click', clearChat);
  $('retry').addEventListener('click', () => { if (lastFailed) sendMessage(lastFailed, true); });
  $('demo-answer').addEventListener('click', () => sendMessage('How can I pay my tuition fees?'));
  $('demo-advisor').addEventListener('click', () => {
    if (pending) return;
    appendMessage('user', 'Demo scenario: I would like support from an advisor.');
    renderResponse({ reply: '', escalate: true, sources: [] });
  });
})();
