/* ===========================================================
   chatbot.js — AI Analytics Assistant (Frontend Logic)
   =========================================================== */

(function () {
  'use strict';

  // ---- State ----
  let isOpen = false;
  let isIngested = false;
  let isLoading = false;

  // ---- DOM References (populated after inject) ----
  let chatWindow, chatMessages, chatInput, sendBtn, ingestBtn, statusDot, statusText;

  // ---- Helpers ----
  const $ = (s) => document.querySelector(s);

  async function postJSON(url, body = {}) {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    return res.json();
  }

  async function getJSON(url) {
    const res = await fetch(url);
    return res.json();
  }

  // ===========================================================
  // Inject Chat UI into the DOM
  // ===========================================================
  function injectChatUI() {
    // Floating Action Button
    const fab = document.createElement('button');
    fab.className = 'chatbot-fab';
    fab.id = 'chatbot-fab';
    fab.title = 'AI Analytics Assistant';
    fab.textContent = '🤖';
    fab.addEventListener('click', toggleChat);
    document.body.appendChild(fab);

    // Chat Window
    const win = document.createElement('div');
    win.className = 'chatbot-window';
    win.id = 'chatbot-window';
    win.innerHTML = `
      <!-- Header -->
      <div class="chatbot-header">
        <div class="chatbot-header-left">
          <div class="chatbot-header-icon">🧠</div>
          <div class="chatbot-header-info">
            <h4>Analytics AI</h4>
            <div class="chatbot-status-badge">
              <span class="chatbot-status-dot" id="chatbot-status-dot"></span>
              <span id="chatbot-status-text">Checking…</span>
            </div>
          </div>
        </div>
        <div class="chatbot-header-actions">
          <button id="chatbot-clear-btn" title="Clear chat">🗑️</button>
          <button id="chatbot-close-btn" title="Close">✕</button>
        </div>
      </div>

      <!-- Ingest Banner -->
      <div class="chatbot-ingest-banner" id="chatbot-ingest-banner">
        <span>Load dashboard data into the AI knowledge base before asking questions.</span>
        <button class="chatbot-ingest-btn" id="chatbot-ingest-btn">⚡ Ingest Data</button>
      </div>

      <!-- Messages -->
      <div class="chatbot-messages" id="chatbot-messages">
        <div class="chat-msg bot">
          <div class="chat-msg-avatar">🧠</div>
          <div class="chat-msg-bubble">
            Hi! I'm your <strong>Analytics AI</strong> assistant. Click <strong>Ingest Data</strong> above to load the dashboard data, then ask me anything about your e-commerce analytics!
          </div>
        </div>
      </div>

      <!-- Input -->
      <div class="chatbot-input-area">
        <input type="text" id="chatbot-input" placeholder="Ask about your data…" autocomplete="off" />
        <button class="chatbot-send-btn" id="chatbot-send-btn" title="Send" disabled>➤</button>
      </div>
    `;
    document.body.appendChild(win);

    // Cache DOM references
    chatWindow  = $('#chatbot-window');
    chatMessages = $('#chatbot-messages');
    chatInput   = $('#chatbot-input');
    sendBtn     = $('#chatbot-send-btn');
    ingestBtn   = $('#chatbot-ingest-btn');
    statusDot   = $('#chatbot-status-dot');
    statusText  = $('#chatbot-status-text');

    // Wire up events
    $('#chatbot-close-btn').addEventListener('click', toggleChat);
    $('#chatbot-clear-btn').addEventListener('click', clearChat);
    ingestBtn.addEventListener('click', handleIngest);
    sendBtn.addEventListener('click', handleSend);
    chatInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !sendBtn.disabled) handleSend();
    });
    chatInput.addEventListener('input', () => {
      sendBtn.disabled = !chatInput.value.trim() || isLoading;
    });

    // Check initial status
    checkStatus();
  }

  // ===========================================================
  // Toggle Chat Window
  // ===========================================================
  function toggleChat() {
    isOpen = !isOpen;
    chatWindow.classList.toggle('open', isOpen);
    if (isOpen) chatInput.focus();
  }

  // ===========================================================
  // Status Check
  // ===========================================================
  async function checkStatus() {
    try {
      const data = await getJSON('/api/chatbot/status');
      isIngested = data.ingested;
      updateStatusUI();
    } catch {
      statusDot.classList.remove('ready');
      statusText.textContent = 'Offline';
    }
  }

  function updateStatusUI() {
    if (isIngested) {
      statusDot.classList.add('ready');
      statusText.textContent = 'Ready';
      ingestBtn.textContent = '✅ Re-ingest';
    } else {
      statusDot.classList.remove('ready');
      statusText.textContent = 'No data loaded';
    }
  }

  // ===========================================================
  // Ingest Data
  // ===========================================================
  async function handleIngest() {
    ingestBtn.disabled = true;
    ingestBtn.textContent = '⏳ Ingesting…';
    addMessage('bot', 'Ingesting dashboard data… This may take a moment. ⏳');

    try {
      const result = await postJSON('/api/chatbot/ingest');

      if (result.status === 'success') {
        isIngested = true;
        updateStatusUI();
        addMessage('bot',
          `✅ **Data ingested successfully!**\n\n` +
          `📊 ${result.chunks} chunks from ${result.sources} data sources.\n\n` +
          `You can now ask me questions about your e-commerce data!`
        );
      } else {
        addMessage('bot', `❌ Ingestion failed: ${result.message}`);
      }
    } catch (err) {
      addMessage('bot', `❌ Error during ingestion: ${err.message}`);
    } finally {
      ingestBtn.disabled = false;
    }
  }

  // ===========================================================
  // Send Question
  // ===========================================================
  async function handleSend() {
    const question = chatInput.value.trim();
    if (!question || isLoading) return;

    // Show user message
    addMessage('user', question);
    chatInput.value = '';
    sendBtn.disabled = true;
    isLoading = true;

    // Show typing indicator
    const typingEl = showTyping();

    try {
      const result = await postJSON('/api/chatbot/ask', { question });

      // Remove typing indicator
      removeTyping(typingEl);

      if (result.error) {
        addMessage('bot', `❌ ${result.error}`);
      } else {
        addMessage('bot', result.answer, result.sources);
      }
    } catch (err) {
      removeTyping(typingEl);
      addMessage('bot', `❌ Failed to get a response: ${err.message}`);
    } finally {
      isLoading = false;
      sendBtn.disabled = !chatInput.value.trim();
    }
  }

  // ===========================================================
  // Message Rendering
  // ===========================================================
  function addMessage(role, text, sources = []) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `chat-msg ${role}`;

    const avatar = role === 'bot' ? '🧠' : '👤';

    // Simple markdown-like bold conversion
    const htmlText = text
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\n/g, '<br>');

    let sourcesHTML = '';
    if (sources && sources.length > 0) {
      sourcesHTML = `
        <div class="chat-msg-sources">
          📎 ${sources.map((s) => `<span>${s}</span>`).join('')}
        </div>`;
    }

    msgDiv.innerHTML = `
      <div class="chat-msg-avatar">${avatar}</div>
      <div>
        <div class="chat-msg-bubble">${htmlText}</div>
        ${sourcesHTML}
      </div>
    `;

    chatMessages.appendChild(msgDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  function showTyping() {
    const typingDiv = document.createElement('div');
    typingDiv.className = 'chat-msg bot';
    typingDiv.id = 'chat-typing';
    typingDiv.innerHTML = `
      <div class="chat-msg-avatar">🧠</div>
      <div class="chat-typing">
        <div class="chat-typing-dot"></div>
        <div class="chat-typing-dot"></div>
        <div class="chat-typing-dot"></div>
      </div>
    `;
    chatMessages.appendChild(typingDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return typingDiv;
  }

  function removeTyping(el) {
    if (el && el.parentNode) el.parentNode.removeChild(el);
  }

  function clearChat() {
    chatMessages.innerHTML = '';
    addMessage('bot', 'Chat cleared. Ask me anything about your e-commerce data! 📊');
  }

  // ===========================================================
  // Boot
  // ===========================================================
  injectChatUI();
})();
