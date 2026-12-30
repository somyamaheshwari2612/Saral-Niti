// backend/static/js/chatbot.js
// Saral Niti - Production-Grade Vernacular Voice & RAG Chatbot
// Features: Code-Mixed NLU, Web Speech Recognition & Synthesis, Inline Scheme Cards & Follow-ups

const CHAT_BACKEND_URL = (typeof window !== 'undefined' && (
  window.SARAL_API_BASE ||
  document.querySelector('meta[name="backend-api"]')?.getAttribute('content') ||
  ((window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') && window.location.port !== '5000'
    ? 'http://127.0.0.1:5000'
    : '')
)) || '';

let recognition = null;
let isRecording = false;
let chatHistory = [];

function escapeChatHtml(str) {
  if (str === null || str === undefined) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function sanitizeChatUrl(url) {
  if (!url) return '#';
  const clean = String(url).trim();
  if (/^https?:\/\//i.test(clean)) return clean;
  return '#';
}

function formatChatBenefit(raw) {
  if (!raw) return 'Government welfare support';
  let str = String(raw).trim();
  if (str.includes('|')) {
    str = str.split('|').map(p => p.trim()).filter(Boolean)[0] || str;
  } else if (str.includes('\n')) {
    str = str.split('\n').map(p => p.trim()).filter(Boolean)[0] || str;
  }
  str = str.replace(/^[-*•|\d.)\s]+/, '').replace(/\s{2,}/g, ' ').trim();
  if (!str) return 'Government welfare support';
  if (str.length > 120) {
    const cut = str.slice(0, 120);
    const sp = cut.lastIndexOf(' ');
    str = (sp > 60 ? cut.slice(0, sp) : cut).replace(/[,;:.!?\-–\s]+$/, '') + '...';
  }
  return str;
}

function renderChatMarkdown(rawText) {
  if (!rawText) return '';
  // 1. Escape HTML first (strict XSS protection)
  let html = escapeChatHtml(String(rawText));

  // 2. Markdown links: [label](https://...)
  html = html.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, label, url) => {
    const safeHref = sanitizeChatUrl(url);
    return `<a href="${safeHref}" target="_blank" rel="noopener noreferrer" class="chat-inline-link">${label}</a>`;
  });

  // 3. Bare URLs not already inside an href or tag
  html = html.replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g, (match, prefix, url) => {
    const trimmed = url.replace(/[.,;!?]+$/, '');
    const trailing = url.slice(trimmed.length);
    const safeHref = sanitizeChatUrl(trimmed);
    return `${prefix}<a href="${safeHref}" target="_blank" rel="noopener noreferrer" class="chat-inline-link">${trimmed}</a>${trailing}`;
  });

  // 4. Inline code: `code`
  html = html.replace(/`([^`\n]+)`/g, '<code class="chat-inline-code">$1</code>');

  // 5. Bold: **text** or __text__
  html = html.replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/__([^_\n]+)__/g, '<strong>$1</strong>');

  // 6. Italic: *text* (avoid touching list bullets or USSD codes like *99*99*1#)
  html = html.replace(/(^|[\s(])\*([^*\s][^*\n]*?)\*(?=[\s).,!?:;]|$)/g, '$1<em>$2</em>');

  // 7. Convert leading markdown bullets (* item / - item) to clean bullet dot
  html = html.replace(/^[ \t]*[*-][ \t]+/gm, '• ');

  // 8. Strip any stray markdown heading hashes (### Heading)
  html = html.replace(/^[ \t]*#{1,4}[ \t]+(.+)$/gm, '<strong>$1</strong>');

  return html;
}

function initChatbot() {
  if (document.getElementById('chatbot-widget')) return;

  const chatHTML = `
  <div id="chatbot-widget" class="saral-chat-widget">
    <!-- TOGGLE BUTTON -->
    <button id="chat-toggle" class="chat-fab" onclick="toggleChat()" aria-label="Open Saral Niti Sahayak">
      <div class="fab-pulse"></div>
      <i class="fa-solid fa-comments chat-open-icon"></i>
      <i class="fa-solid fa-xmark chat-close-icon" style="display:none;"></i>
      <span class="chat-badge-dot"></span>
    </button>

    <!-- CHAT BOX -->
    <div id="chat-box" class="chat-card">
      <!-- HEADER -->
      <div class="chat-header">
        <div class="chat-header-info">
          <div class="chat-avatar">
            <i class="fa-solid fa-landmark" style="font-size:16px;"></i>
          </div>
          <div>
            <div class="chat-title">Saral Niti Sahayak</div>
            <div class="chat-status">
              <span class="status-dot"></span>
              <span>Online • Voice &amp; Scheme Helper</span>
            </div>
          </div>
        </div>
        <div class="chat-header-actions">
          <button class="copilot-toggle-btn" id="chatCopilotBtn" type="button" onclick="toggleCopilotMode()" title="Guided Quick-Tap Co-Pilot (Zero Typing)">
            <i class="fa-solid fa-compass"></i> <span>Co-Pilot</span>
          </button>
          <select id="chatLangSelect" class="chat-lang-select" onchange="setChatPreferredLang(this.value)" aria-label="Chatbot reply language" title="Choose reply language">
            <option value="auto">Auto</option>
            <option value="English">English</option>
            <option value="Hindi">हिन्दी</option>
            <option value="Hinglish">Hinglish</option>
            <option value="Tamil">தமிழ்</option>
            <option value="Telugu">తెలుగు</option>
            <option value="Bengali">বাংলা</option>
            <option value="Marathi">मराठी</option>
            <option value="Kannada">ಕನ್ನಡ</option>
            <option value="Gujarati">ગુજરાતી</option>
            <option value="Punjabi">ਪੰਜਾਬੀ</option>
            <option value="Malayalam">മലയാളം</option>
          </select>
          <button class="chat-header-reset" id="chatResetBtn" onclick="resetChatConversation()" aria-label="New chat" title="Start new conversation">
            <i class="fa-solid fa-rotate-right"></i>
          </button>
          <button class="chat-header-close" onclick="toggleChat()" aria-label="Close chat">✕</button>
        </div>
      </div>

      <!-- FAMILY PERSONA SELECTOR BAR -->
      <div id="chat-persona-bar" class="chat-persona-bar">
        <div class="chat-persona-label">
          <i class="fa-solid fa-people-roof"></i>
          <span>Advising:</span>
        </div>
        <div class="chat-persona-chips" id="chatPersonaChips"></div>
        <button class="chat-persona-add-btn" type="button" onclick="openAddFamilyMemberModal()" title="Add Family Member">
          <i class="fa-solid fa-plus"></i> Add
        </button>
        <button class="chat-persona-add-btn" id="chatOfflineVoiceBtn" type="button" onclick="downloadOfflineVoicePack()" title="Download on-device TinyASR voice pack (no API limits)" style="margin-left:auto; display:none;">
          <i class="fa-solid fa-download"></i> Offline
        </button>
      </div>

      <!-- ACCESSIBILITY CO-PILOT QUICK-TAP SLOT BAR -->
      <div id="copilotSlotBar" class="copilot-slot-bar" style="display:none;">
        <div class="copilot-header-row">
          <span id="copilotGuideTitle">🧭 Tap options (no typing needed):</span>
          <button type="button" class="copilot-go-btn" id="copilotGoBtn" onclick="submitCopilotQuery()">
            <i class="fa-solid fa-wand-magic-sparkles"></i> <span id="copilotGoLabel">Find Schemes</span>
          </button>
        </div>
        <div class="copilot-chips-scroll" id="copilotChipsContainer"></div>
      </div>

      <!-- MESSAGES CONTAINER -->
      <div id="chat-messages" class="chat-body">
        <div class="bot-msg-wrap">
          <div class="bot-msg-header">
            <span class="bot-label">Saral Niti Sahayak</span>
            <button class="speech-btn" onclick="speakFromElement(this)" title="Listen to response" aria-label="Listen">
              <i class="fa-solid fa-volume-high"></i>
            </button>
          </div>
          <div class="bot-msg">
            Namaste! I am your <strong>Saral Niti Sahayak</strong>.
            You can type or speak in <strong>Hindi, Hinglish, or English</strong>.
            Ask me about any central or state government scheme, eligibility, or benefits!
          </div>
        </div>
        
        <!-- INITIAL QUICK PROMPTS -->
        <div class="chat-quick-tags" id="chatQuickTags">
          <button class="quick-chip" onclick="sendQuickMessage('PM-KISAN eligibility for farmers')"><i class="fa-solid fa-seedling"></i> PM-KISAN Farmer Support</button>
          <button class="quick-chip" onclick="sendQuickMessage('Ayushman Bharat free health card')"><i class="fa-solid fa-heart-pulse"></i> Ayushman ₹5 Lakh Health Cover</button>
          <button class="quick-chip" onclick="sendQuickMessage('Post-matric scholarships for SC ST OBC students')"><i class="fa-solid fa-graduation-cap"></i> Scholarships for Students</button>
          <button class="quick-chip" onclick="sendQuickMessage('Kutcha makan ke liye PM Awas Yojana')"><i class="fa-solid fa-house"></i> PM Awas Housing Scheme</button>
        </div>
      </div>

      <!-- INPUT BAR WITH VOICE MIC -->
      <div class="chat-footer">
        <button id="chatMicBtn" class="chat-mic-btn" type="button" onclick="toggleVoiceInput()" aria-label="Speak in Hindi or English" title="Speak in Hindi/English">
          <i class="fa-solid fa-microphone"></i>
        </button>
        <input 
          id="chat-input" 
          type="text" 
          aria-label="Ask about a government scheme"
          placeholder="Ask in Hindi, English or Hinglish..."
          onkeypress="handleKey(event)"
          autocomplete="off"
        />
        <button id="chatSendBtn" class="chat-send-btn" onclick="sendMessage()" aria-label="Send message">
          <i class="fa-solid fa-paper-plane"></i>
        </button>
      </div>
    </div>
  </div>`;

  document.body.insertAdjacentHTML('beforeend', chatHTML);
  injectChatStyles();
  const sel = document.getElementById('chatLangSelect');
  if (sel) {
    try { sel.value = localStorage.getItem('saral_chat_lang') || 'auto'; } catch (e) {}
  }
  refreshOfflineVoiceButton();
}

function setChatPreferredLang(val) {
  try { localStorage.setItem('saral_chat_lang', val || 'auto'); } catch (e) {}
  refreshOfflineVoiceButton();
}

function getSelectedChatLang() {
  const sel = document.getElementById('chatLangSelect');
  if (sel && sel.value) return sel.value;
  try { return localStorage.getItem('saral_chat_lang') || 'auto'; } catch (e) { return 'auto'; }
}

async function refreshOfflineVoiceButton() {
  const btn = document.getElementById('chatOfflineVoiceBtn');
  if (!btn || !window.SaralTinyASR || !window.SaralTinyASR.isSupported()) return;
  btn.style.display = 'inline-flex';
  const lang = getSelectedChatLang();
  const info = window.SaralTinyASR.getPackInfo(lang);
  const cached = await window.SaralTinyASR.isPackCached(lang);
  if (cached) {
    btn.disabled = false;
    btn.innerHTML = '<i class="fa-solid fa-circle-check"></i> Offline';
    btn.title = `On-device TinyASR ready (${info.label}) — zero API limits`;
    btn.style.borderColor = '#16a34a';
    btn.style.color = '#16a34a';
  } else {
    btn.disabled = false;
    btn.innerHTML = `<i class="fa-solid fa-download"></i> ~${Math.round(info.mb)}MB`;
    btn.title = `Download offline voice pack for ${info.label} (uses Whisper fallback until downloaded)`;
    btn.style.borderColor = '';
    btn.style.color = '';
  }
}

async function downloadOfflineVoicePack() {
  const btn = document.getElementById('chatOfflineVoiceBtn');
  if (!window.SaralTinyASR || !window.SaralTinyASR.isSupported()) return;
  const lang = getSelectedChatLang();
  if (await window.SaralTinyASR.isPackCached(lang)) return;
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> 0%';
  }
  try {
    await window.SaralTinyASR.downloadPack(lang, (pct) => {
      if (btn) btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> ${pct}%`;
    });
  } catch (err) {
    console.warn('TinyASR pack download failed:', err);
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> Retry';
    }
    return;
  }
  refreshOfflineVoiceButton();
}

function injectChatStyles() {
  const style = document.createElement('style');
  style.textContent = `
    .saral-chat-widget {
      position: fixed;
      bottom: 24px;
      right: 24px;
      z-index: 9999;
      font-family: var(--font-sans, 'Sora', sans-serif);
    }
    
    .chat-fab {
      position: relative;
      width: 58px;
      height: 58px;
      border-radius: 50%;
      background: linear-gradient(135deg, #FF6B00 0%, #FF8C3A 100%);
      color: white;
      border: none;
      font-size: 24px;
      cursor: pointer;
      box-shadow: 0 8px 24px rgba(255, 107, 0, 0.4);
      display: flex;
      align-items: center;
      justify-content: center;
      transition: transform 0.25s cubic-bezier(0.34, 1.56, 0.64, 1), box-shadow 0.25s ease;
    }
    .copilot-toggle-btn {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      background: rgba(255, 255, 255, 0.16);
      color: #fff;
      border: 1px solid rgba(255, 255, 255, 0.3);
      border-radius: 999px;
      padding: 3px 9px;
      font-size: 11px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.2s ease;
    }
    .copilot-toggle-btn.active, .copilot-toggle-btn:hover {
      background: #FF6B00;
      border-color: #FF6B00;
    }
    .copilot-slot-bar {
      background: #FFF7ED;
      border-bottom: 1px solid #FED7AA;
      padding: 8px 12px;
      font-size: 11.5px;
    }
    .dark-mode .copilot-slot-bar {
      background: #1E293B;
      border-bottom-color: #334155;
      color: #F8FAFC;
    }
    .copilot-header-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 6px;
      font-weight: 600;
      color: #9A3412;
    }
    .dark-mode .copilot-header-row { color: #FDBA74; }
    .copilot-go-btn {
      background: linear-gradient(135deg, #FF6B00, #EA580C);
      color: #fff;
      border: none;
      border-radius: 999px;
      padding: 4px 11px;
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }
    .copilot-chips-scroll {
      display: flex;
      flex-wrap: wrap;
      gap: 5px;
      max-height: 92px;
      overflow-y: auto;
    }
    .copilot-chip {
      background: #fff;
      color: #1E293B;
      border: 1px solid #E2E8F0;
      border-radius: 999px;
      padding: 4px 9px;
      font-size: 11px;
      font-weight: 500;
      cursor: pointer;
      transition: all 0.15s ease;
    }
    .copilot-chip.selected {
      background: #FF6B00;
      color: #fff;
      border-color: #FF6B00;
      font-weight: 600;
    }
    .dark-mode .copilot-chip {
      background: #0F172A;
      color: #E2E8F0;
      border-color: #334155;
    }
    .dark-mode .copilot-chip.selected {
      background: #FF6B00;
      color: #fff;
      border-color: #FF6B00;
    }
    .chat-fab:hover {
      transform: scale(1.08) translateY(-2px);
      box-shadow: 0 12px 28px rgba(255, 107, 0, 0.5);
    }
    .chat-fab:active {
      transform: scale(0.95);
    }
    
    .fab-pulse {
      position: absolute;
      inset: -4px;
      border-radius: 50%;
      border: 2px solid rgba(255, 107, 0, 0.4);
      animation: pulseGlow 2s infinite;
      pointer-events: none;
    }
    
    .chat-badge-dot {
      position: absolute;
      top: 2px;
      right: 2px;
      width: 14px;
      height: 14px;
      background: #10B981;
      border: 2px solid #FFFFFF;
      border-radius: 50%;
    }
    
    .chat-card {
      display: none;
      flex-direction: column;
      width: 380px;
      height: min(520px, calc(100vh - 110px));
      max-height: calc(100vh - 110px);
      background: #FFFFFF;
      border-radius: 20px;
      box-shadow: 0 16px 40px rgba(11, 19, 43, 0.22);
      border: 1px solid rgba(226, 232, 240, 0.9);
      margin-bottom: 12px;
      overflow: hidden;
      animation: chatSlideUp 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    }

    .chat-inline-link {
      color: #EA580C;
      font-weight: 600;
      text-decoration: underline;
      word-break: break-all;
    }
    .chat-inline-link:hover {
      color: #C2410C;
    }
    .chat-inline-code {
      background: #F1F5F9;
      color: #0F172A;
      padding: 1px 5px;
      border-radius: 4px;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 12px;
    }
    html.dark-mode .chat-inline-code {
      background: #1E293B;
      color: #FDBA74;
    }
    html.dark-mode .chat-inline-link {
      color: #FB923C;
    }
    .saral-chat-widget.chat-is-open .chat-fab {
      display: none;
    }
    
    @keyframes chatSlideUp {
      from { opacity: 0; transform: translateY(12px) scale(0.97); }
      to { opacity: 1; transform: translateY(0) scale(1); }
    }
    
    .chat-persona-bar {
      background: #F8FAFC;
      border-bottom: 1px solid #E2E8F0;
      padding: 7px 12px;
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 11.5px;
      overflow: hidden;
      flex-shrink: 0;
    }
    .chat-persona-label {
      display: flex;
      align-items: center;
      gap: 4px;
      font-weight: 700;
      color: #64748B;
      white-space: nowrap;
    }
    .chat-persona-chips {
      display: flex;
      align-items: center;
      gap: 6px;
      overflow-x: auto;
      scrollbar-width: none;
      -ms-overflow-style: none;
      flex: 1;
    }
    .chat-persona-chips::-webkit-scrollbar {
      display: none;
    }
    .chat-persona-chip {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 3px 8px;
      border-radius: 12px;
      background: #FFFFFF;
      border: 1px solid #CBD5E1;
      color: #334155;
      font-size: 11px;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
      transition: all 0.15s ease;
    }
    .chat-persona-chip:hover {
      border-color: #FF6B00;
      color: #FF6B00;
    }
    .chat-persona-chip.active {
      background: #FF6B00;
      color: #FFFFFF;
      border-color: #FF6B00;
      box-shadow: 0 2px 6px rgba(255, 107, 0, 0.25);
    }
    .chat-persona-add-btn {
      background: transparent;
      border: 1px dashed #FF6B00;
      color: #FF6B00;
      padding: 3px 7px;
      border-radius: 12px;
      font-size: 10.5px;
      font-weight: 700;
      cursor: pointer;
      white-space: nowrap;
      display: inline-flex;
      align-items: center;
      gap: 3px;
      transition: all 0.15s ease;
    }
    .chat-persona-add-btn:hover {
      background: rgba(255, 107, 0, 0.1);
    }

    .chat-header {
      background: linear-gradient(135deg, #0B132B 0%, #1C2541 100%);
      color: white;
      padding: 14px 18px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-bottom: 2.5px solid #FF6B00;
    }
    
    .chat-header-info {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    
    .chat-avatar {
      width: 38px;
      height: 38px;
      border-radius: 50%;
      background: rgba(255, 255, 255, 0.15);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 20px;
      border: 1.5px solid rgba(255, 255, 255, 0.25);
    }
    
    .chat-title {
      font-size: 14.5px;
      font-weight: 700;
      letter-spacing: -0.01em;
    }
    
    .chat-status {
      font-size: 11px;
      color: #94A3B8;
      display: flex;
      align-items: center;
      gap: 6px;
      margin-top: 2px;
    }
    
    .status-dot {
      width: 6px;
      height: 6px;
      background: #10B981;
      border-radius: 50%;
      box-shadow: 0 0 6px #10B981;
    }
    
    .chat-header-reset {
      background: rgba(255, 255, 255, 0.12);
      border: 1px solid rgba(255, 255, 255, 0.25);
      color: #FFFFFF;
      font-size: 11px;
      cursor: pointer;
      padding: 4px 7px;
      border-radius: 6px;
      transition: all 0.2s;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    .chat-header-reset:hover {
      background: rgba(255, 255, 255, 0.25);
      transform: rotate(90deg);
    }

    .chat-header-actions {
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .chat-lang-select {
      background: rgba(255, 255, 255, 0.14);
      color: #F8FAFC;
      border: 1px solid rgba(255, 255, 255, 0.25);
      font-size: 11px;
      font-weight: 600;
      padding: 3px 6px;
      border-radius: 6px;
      cursor: pointer;
      outline: none;
      max-width: 82px;
    }
    .chat-lang-select option {
      background: #0F172A;
      color: #F8FAFC;
    }

    .chat-lang-tag {
      background: rgba(255, 255, 255, 0.12);
      color: #F8FAFC;
      font-size: 11px;
      font-weight: 700;
      padding: 3px 8px;
      border-radius: 9999px;
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }
    
    .chat-header-close {
      background: rgba(255, 255, 255, 0.12);
      border: none;
      color: white;
      width: 28px;
      height: 28px;
      border-radius: 50%;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 14px;
      transition: background 0.2s;
    }
    .chat-header-close:hover {
      background: rgba(255, 255, 255, 0.25);
    }
    
    .chat-body {
      flex: 1;
      overflow-y: auto;
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 14px;
      background: #F8FAFC;
    }

    .bot-msg-wrap {
      display: flex;
      flex-direction: column;
      gap: 4px;
      align-self: flex-start;
      max-width: 90%;
    }

    .bot-msg-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 4px;
    }

    .bot-label {
      font-size: 11px;
      font-weight: 700;
      color: #64748B;
      text-transform: uppercase;
      letter-spacing: 0.03em;
    }

    .speech-btn {
      background: transparent;
      border: none;
      color: #64748B;
      cursor: pointer;
      font-size: 13px;
      padding: 2px 6px;
      border-radius: 4px;
      transition: color 0.2s;
    }
    .speech-btn:hover {
      color: #FF6B00;
    }
    .speech-btn.speaking {
      color: #DC2626;
      animation: pulseSpeaking 1s infinite alternate;
    }

    @keyframes pulseSpeaking {
      from { transform: scale(1); }
      to { transform: scale(1.15); }
    }
    
    .bot-msg {
      background: #FFFFFF;
      color: #1E293B;
      border-radius: 14px 14px 14px 2px;
      padding: 12px 16px;
      font-size: 13.5px;
      line-height: 1.55;
      white-space: pre-line;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06);
      border: 1px solid #E2E8F0;
    }
    
    .user-msg {
      background: linear-gradient(135deg, #FF6B00 0%, #E65A00 100%);
      color: white;
      border-radius: 14px 14px 2px 14px;
      padding: 10px 16px;
      max-width: 84%;
      font-size: 13.5px;
      line-height: 1.5;
      align-self: flex-end;
      box-shadow: 0 3px 10px rgba(255, 107, 0, 0.25);
      word-break: break-word;
    }
    
    /* Inline Scheme Cards in Chat */
    .chat-scheme-card {
      background: #FFFFFF;
      border: 1px solid #E2E8F0;
      border-left: 3.5px solid #FF6B00;
      border-radius: 10px;
      padding: 10px 12px;
      margin-top: 6px;
      box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
    }
    .chat-scheme-badge {
      display: inline-block;
      font-size: 10.5px;
      font-weight: 700;
      color: #047857;
      background: #ECFDF5;
      padding: 2px 8px;
      border-radius: 9999px;
      text-transform: capitalize;
      margin-bottom: 4px;
    }
    .chat-scheme-title {
      font-size: 12.5px;
      font-weight: 700;
      color: #0B132B;
      line-height: 1.35;
      margin-bottom: 4px;
    }
    .chat-scheme-benefit {
      font-size: 11.5px;
      color: #475569;
      line-height: 1.4;
      margin-bottom: 8px;
    }
    .chat-scheme-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 11.5px;
      font-weight: 700;
      color: #FF6B00;
      text-decoration: none;
      background: #FFF7ED;
      border: 1px solid #FFEDD5;
      padding: 4px 10px;
      border-radius: 6px;
      transition: all 0.2s;
    }
    .chat-scheme-btn:hover {
      background: #FF6B00;
      color: #FFFFFF;
      border-color: #FF6B00;
    }

    .chat-quick-tags {
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-top: 4px;
    }
    
    .quick-chip {
      background: white;
      border: 1px solid #E2E8F0;
      color: #334155;
      font-size: 12px;
      font-weight: 600;
      padding: 8px 12px;
      border-radius: 10px;
      cursor: pointer;
      text-align: left;
      transition: all 0.2s;
      box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
    }
    .quick-chip:hover {
      background: #FFF4ED;
      border-color: #FED7AA;
      color: #C2410C;
      transform: translateX(3px);
    }
    
    .chat-footer {
      display: flex;
      align-items: center;
      gap: 8px;
      border-top: 1px solid #E2E8F0;
      padding: 10px 14px;
      background: #FFFFFF;
    }

    .chat-mic-btn {
      background: #F1F5F9;
      color: #475569;
      border: 1px solid #CBD5E1;
      border-radius: 10px;
      width: 38px;
      height: 38px;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 15px;
      transition: all 0.2s;
    }
    .chat-mic-btn:hover {
      background: #E2E8F0;
      color: #0B132B;
    }
    .chat-mic-btn.recording {
      background: #FEF2F2;
      color: #DC2626;
      border-color: #F87171;
      animation: pulseMic 1.2s infinite;
    }

    @keyframes pulseMic {
      0% { box-shadow: 0 0 0 0 rgba(220, 38, 38, 0.4); }
      70% { box-shadow: 0 0 0 8px rgba(220, 38, 38, 0); }
      100% { box-shadow: 0 0 0 0 rgba(220, 38, 38, 0); }
    }
    
    .chat-footer input {
      flex: 1;
      border: 1px solid #E2E8F0;
      border-radius: 10px;
      outline: none;
      padding: 10px 14px;
      font-size: 13px;
      font-family: inherit;
      color: #0F172A;
      background: #F8FAFC;
      transition: border-color 0.2s, box-shadow 0.2s;
    }
    .chat-footer input:focus {
      border-color: #FF6B00;
      background: white;
      box-shadow: 0 0 0 2px rgba(255, 107, 0, 0.15);
    }
    
    .chat-send-btn {
      background: #FF6B00;
      color: white;
      border: none;
      border-radius: 10px;
      width: 38px;
      height: 38px;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 14px;
      transition: background 0.2s, transform 0.15s;
      box-shadow: 0 2px 8px rgba(255, 107, 0, 0.3);
    }
    .chat-send-btn:hover {
      background: #E65A00;
      transform: scale(1.05);
    }
    .chat-send-btn:active {
      transform: scale(0.95);
    }

    @media (max-width: 480px) {
      .chat-card {
        width: calc(100vw - 32px);
        height: 75vh;
        right: 16px;
        bottom: 16px;
      }
    }
  `;
  document.head.appendChild(style);
  setTimeout(renderChatPersonaChips, 100);
}

function toggleChat() {
  const widget = document.getElementById('chatbot-widget');
  const box = document.getElementById('chat-box');
  const openIcon = document.querySelector('.chat-open-icon');
  const closeIcon = document.querySelector('.chat-close-icon');
  if (!box) return;
  const isHidden = box.style.display === 'none' || !box.style.display;

  box.style.display = isHidden ? 'flex' : 'none';
  if (widget) widget.classList.toggle('chat-is-open', isHidden);
  if (openIcon && closeIcon) {
    openIcon.style.display = isHidden ? 'none' : 'block';
    closeIcon.style.display = isHidden ? 'block' : 'none';
  }

  if (isHidden) {
    if (typeof renderChatPersonaChips === 'function') renderChatPersonaChips();
    const input = document.getElementById('chat-input');
    if (input) setTimeout(() => input.focus(), 150);
  }
}

function handleKey(event) {
  if (event.key === 'Enter') sendMessage();
}

function sendQuickMessage(query) {
  const input = document.getElementById('chat-input');
  if (input) input.value = query;
  sendMessage();
}

// ══════════════════════════════════════════════════
//  WEB NATIVE SPEECH RECOGNITION (Speech-to-Text)
// ══════════════════════════════════════════════════
function initSpeechRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) return null;

  const rec = new SpeechRecognition();
  rec.continuous = false;
  rec.interimResults = true;
  rec.lang = 'hi-IN'; // Recognizes Hindi and Indian English seamlessly

  rec.onstart = () => {
    isRecording = true;
    const micBtn = document.getElementById('chatMicBtn');
    const input = document.getElementById('chat-input');
    if (micBtn) micBtn.classList.add('recording');
    if (input) input.placeholder = 'Listening... (Aap bol sakte hain)';
  };

  rec.onresult = (event) => {
    const transcript = Array.from(event.results)
      .map(result => result[0].transcript)
      .join('');
    const input = document.getElementById('chat-input');
    if (input) input.value = transcript;
  };

  rec.onerror = (event) => {
    console.warn('Speech recognition status:', event.error);
    stopVoiceInput();
  };

  rec.onend = () => {
    stopVoiceInput();
    const input = document.getElementById('chat-input');
    if (input && input.value.trim().length > 0) {
      sendMessage();
    }
  };

  return rec;
}

let chatMediaRecorder = null;
let chatAudioChunks = [];
let isChatAudioRecording = false;

async function toggleVoiceInput() {
  // Prefer on-device TinyASR whenever the selected language pack is downloaded
  const selectedLang = getSelectedChatLang();
  const useTinyASR =
    window.SaralTinyASR &&
    window.SaralTinyASR.isSupported() &&
    (await window.SaralTinyASR.isPackCached(selectedLang));

  if (useTinyASR) {
    if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
      if (isChatAudioRecording) {
        stopChatMediaRecorder();
      } else {
        startChatMediaRecorder(true);
      }
    } else {
      alert('Voice input requires microphone access. Please allow microphone permissions.');
    }
    return;
  }

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (SpeechRecognition) {
    if (!recognition) {
      recognition = initSpeechRecognition();
    }
    if (isRecording) {
      try { recognition.stop(); } catch (e) {}
      stopVoiceInput();
    } else {
      try {
        recognition.start();
      } catch (e) {
        recognition = initSpeechRecognition();
        if (recognition) recognition.start();
      }
    }
    return;
  }

  // Universal MediaRecorder + Groq Whisper Fallback for Firefox & unsupported browsers
  if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
    if (isChatAudioRecording) {
      stopChatMediaRecorder();
    } else {
      startChatMediaRecorder(false);
    }
  } else {
    alert('Voice input requires microphone access. Please allow microphone permissions.');
  }
}

async function startChatMediaRecorder(preferTinyASR = false) {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    chatAudioChunks = [];
    let mimeType = 'audio/webm;codecs=opus';
    if (typeof MediaRecorder !== 'undefined' && !MediaRecorder.isTypeSupported(mimeType)) {
      mimeType = MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : '';
    }

    chatMediaRecorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
    chatMediaRecorder.ondataavailable = e => { if (e.data && e.data.size > 0) chatAudioChunks.push(e.data); };
    chatMediaRecorder.onstop = async () => {
      stream.getTracks().forEach(t => t.stop());
      if (chatAudioChunks.length > 0) {
        const audioBlob = new Blob(chatAudioChunks, { type: chatMediaRecorder.mimeType || 'audio/webm' });
        const input = document.getElementById('chat-input');
        let transcript = null;

        // Tier 1 (Zero-cost, Offline): TinyASR on-device WASM when pack is cached
        if (preferTinyASR && window.SaralTinyASR) {
          if (input) input.placeholder = 'Transcribing offline with TinyASR...';
          try {
            transcript = await window.SaralTinyASR.transcribeBlob(audioBlob, getSelectedChatLang());
          } catch (tinyErr) {
            console.warn('TinyASR failed, falling back to Groq Whisper:', tinyErr);
          }
        }

        // Tier 2 (Fallback): Groq Whisper API (untouched, rate-limited with Upstash Redis)
        if (!transcript) {
          const formData = new FormData();
          formData.append('file', audioBlob, 'chat_voice.webm');
          if (input) input.placeholder = 'Transcribing voice with Whisper...';
          try {
            const res = await fetch('/api/voice/transcribe', { method: 'POST', body: formData });
            const data = await res.json();
            if (data && data.raw_transcript) {
              transcript = data.raw_transcript;
            }
          } catch (err) {
            console.error('Chat voice error:', err);
          }
        }

        if (transcript) {
          if (input) input.value = transcript;
          sendMessage();
        }
        stopChatMediaRecorder(false);
      }
    };

    chatMediaRecorder.start();
    isChatAudioRecording = true;
    const micBtn = document.getElementById('chatMicBtn');
    const input = document.getElementById('chat-input');
    if (micBtn) micBtn.classList.add('recording');
    if (input) input.placeholder = 'Listening... (Tap mic when done)';
  } catch (err) {
    console.error('Failed to start chat voice recording:', err);
    stopChatMediaRecorder(false);
  }
}

function stopChatMediaRecorder(triggerProcess = true) {
  isChatAudioRecording = false;
  const micBtn = document.getElementById('chatMicBtn');
  const input = document.getElementById('chat-input');
  if (micBtn) micBtn.classList.remove('recording');
  if (input) input.placeholder = 'Type or tap mic to speak in Hindi/English...';
  if (chatMediaRecorder && chatMediaRecorder.state !== 'inactive') {
    if (triggerProcess) {
      chatMediaRecorder.stop();
    } else {
      chatAudioChunks = [];
      chatMediaRecorder.stop();
    }
  }
}

function stopVoiceInput() {
  isRecording = false;
  const micBtn = document.getElementById('chatMicBtn');
  const input = document.getElementById('chat-input');
  if (micBtn) micBtn.classList.remove('recording');
  if (input) input.placeholder = 'Type or tap mic to speak in Hindi/English...';
}

// ══════════════════════════════════════════════════
//  WEB NATIVE SPEECH SYNTHESIS (Text-to-Speech)
// ══════════════════════════════════════════════════
function speakFromElement(btn) {
  const wrap = btn.closest('.bot-msg-wrap');
  if (!wrap) return;
  const msgEl = wrap.querySelector('.bot-msg');
  if (!msgEl) return;
  speakMessage(btn, msgEl.textContent);
}

function detectSpeechLang(text) {
  const s = String(text || '');
  if (/[\u0B80-\u0BFF]/.test(s)) return { lang: 'ta-IN', prefix: 'ta', name: 'Tamil' };
  if (/[\u0C00-\u0C7F]/.test(s)) return { lang: 'te-IN', prefix: 'te', name: 'Telugu' };
  if (/[\u0980-\u09FF]/.test(s)) return { lang: 'bn-IN', prefix: 'bn', name: 'Bengali' };
  if (/[\u0A80-\u0AFF]/.test(s)) return { lang: 'gu-IN', prefix: 'gu', name: 'Gujarati' };
  if (/[\u0C80-\u0CFF]/.test(s)) return { lang: 'kn-IN', prefix: 'kn', name: 'Kannada' };
  if (/[\u0D00-\u0D7F]/.test(s)) return { lang: 'ml-IN', prefix: 'ml', name: 'Malayalam' };
  if (/[\u0A00-\u0A7F]/.test(s)) return { lang: 'pa-IN', prefix: 'pa', name: 'Punjabi' };
  if (/[\u0B00-\u0B7F]/.test(s)) return { lang: 'or-IN', prefix: 'or', name: 'Odia' };
  if (/[\u0600-\u06FF]/.test(s)) return { lang: 'ur-IN', prefix: 'ur', name: 'Urdu' };
  if (/[\u0900-\u097F]/.test(s)) return { lang: 'hi-IN', prefix: 'hi', name: 'Hindi' };
  return { lang: 'en-IN', prefix: 'en', name: 'English' };
}

function pickWarmVoice(langInfo) {
  if (!('speechSynthesis' in window)) return null;
  const voices = window.speechSynthesis.getVoices() || [];
  if (!voices.length) return null;

  const prefix = langInfo.prefix;
  const isHindi = prefix === 'hi';
  const isEnglish = prefix === 'en';

  const preferred = isHindi
    ? [
        /google.*हिन्दी|google.*hindi/i,
        /microsoft.*swara.*natural/i,
        /microsoft.*madhur.*natural/i,
        /microsoft.*heera/i,
        /microsoft.*kalpana/i,
        /lekha/i
      ]
    : isEnglish
    ? [
        /microsoft.*neerja.*natural/i,
        /microsoft.*prabhat.*natural/i,
        /google.*english.*india/i,
        /microsoft.*heera/i,
        /microsoft.*ravi/i,
        /veena|rishi/i
      ]
    : [
        new RegExp(`google.*${langInfo.name}`, 'i'),
        new RegExp(`microsoft.*natural.*${langInfo.name}|${langInfo.lang}`, 'i')
      ];

  for (const pat of preferred) {
    const match = voices.find(v => pat.test(v.name));
    if (match) return match;
  }

  return voices.find(v => (v.lang || '').toLowerCase().startsWith(langInfo.lang.toLowerCase()))
    || voices.find(v => (v.lang || '').toLowerCase().startsWith(prefix))
    || null;
}

if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
  try { window.speechSynthesis.getVoices(); } catch (e) {}
  try { window.speechSynthesis.onvoiceschanged = () => { try { window.speechSynthesis.getVoices(); } catch (e) {} }; } catch (e) {}
}

function cleanTextForSpeech(rawText, langInfo) {
  const isIndic = langInfo && langInfo.prefix !== 'en';
  const rupeeWord = (langInfo && langInfo.prefix === 'hi') ? ' रुपये' : ' rupees';

  return String(rawText || '')
    // Remove commas inside formatted numbers FIRST (6,000 -> 6000, 1,20,000 -> 120000)
    .replace(/(\d),(\d)/g, '$1$2')
    .replace(/(\d),(\d)/g, '$1$2')
    // Replace markdown/unicode bullets & separators with natural speech pauses (never say "times")
    .replace(/^[ \t]*[•·▪▸►◦‣⁃*\-– - ×]\s+/gm, '. ')
    .replace(/[•·▪▸►◦‣⁃×]/g, ', ')
    // Speak rupee amounts naturally in the matching language
    .replace(/₹\s*(\d+(?:\.\d+)?)/g, `$1${rupeeWord}`)
    .replace(/\bRs\.?\s*(\d+(?:\.\d+)?)/gi, `$1${rupeeWord}`)
    // Remove markdown syntax, links, and emojis
    .replace(/[#*_~`|]/g, '')
    .replace(/https?:\/\/\S+/g, '')
    .replace(/[\u{1F600}-\u{1F64F}\u{1F300}-\u{1F5FF}\u{1F680}-\u{1F6FF}\u{1F1E0}-\u{1F1FF}\u{2600}-\u{27BF}\u{FE00}-\u{FE0F}]/gu, '')
    // Help Hindi TTS pronounce 'वर्ष' naturally
    .replace(/वर्ष/g, isIndic ? 'साल' : 'years')
    // Convert newlines into gentle pauses
    .replace(/\n+/g, '. ')
    .replace(/\s*([.,!?])\s*/g, '$1 ')
    .replace(/\.{2,}/g, '.')
    .replace(/,\s*\./g, '.')
    .replace(/^\s*[.,;:]+\s*/, '')
    .replace(/\s{2,}/g, ' ')
    .trim();
}

function scrollChatToMessageTop(container, el) {
  if (!container || !el) return;
  requestAnimationFrame(() => {
    const cRect = container.getBoundingClientRect();
    const eRect = el.getBoundingClientRect();
    const targetTop = Math.max(0, container.scrollTop + (eRect.top - cRect.top) - 8);
    container.scrollTo({ top: targetTop, behavior: 'smooth' });
  });
}

function speakMessage(btn, rawText) {
  if (!('speechSynthesis' in window)) {
    alert('Text-to-speech audio is not supported by your browser.');
    return;
  }

  if (window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
    document.querySelectorAll('.speech-btn').forEach(b => {
      b.classList.remove('speaking');
      b.innerHTML = '<i class="fa-solid fa-volume-high"></i>';
    });
    if (btn.getAttribute('data-speaking') === 'true') {
      btn.setAttribute('data-speaking', 'false');
      return;
    }
  }

  const langInfo = detectSpeechLang(rawText);
  const cleanText = cleanTextForSpeech(rawText, langInfo);
  if (!cleanText) return;

  const warmVoice = pickWarmVoice(langInfo);
  // Honestly inform user when their OS/browser has no voice pack for an Indic language (e.g. Tamil)
  // instead of silently passing Tamil script to an English voice that skips all Tamil letters!
  if (langInfo.prefix !== 'en' && !warmVoice) {
    const msgWrap = btn.closest('.bot-msg-wrap');
    if (msgWrap && !msgWrap.querySelector('.tts-missing-note')) {
      const note = document.createElement('div');
      note.className = 'tts-missing-note';
      note.style.cssText = 'font-size:11px;color:#B45309;background:#FFFBEB;border:1px solid #FDE68A;border-radius:8px;padding:6px 10px;margin-top:4px;';
      note.textContent = `No ${langInfo.name} voice is installed on this browser/device, so it cannot read ${langInfo.name} text aloud.`;
      msgWrap.appendChild(note);
    }
    return;
  }

  const utterance = new SpeechSynthesisUtterance(cleanText);
  utterance.lang = langInfo.lang;
  if (warmVoice) utterance.voice = warmVoice;
  utterance.rate = langInfo.prefix === 'en' ? 0.94 : 0.92;
  utterance.pitch = 1.02;

  btn.setAttribute('data-speaking', 'true');
  btn.classList.add('speaking');
  btn.innerHTML = '<i class="fa-solid fa-volume-xmark"></i>';

  utterance.onend = () => {
    btn.setAttribute('data-speaking', 'false');
    btn.classList.remove('speaking');
    btn.innerHTML = '<i class="fa-solid fa-volume-high"></i>';
  };

  utterance.onerror = () => {
    btn.setAttribute('data-speaking', 'false');
    btn.classList.remove('speaking');
    btn.innerHTML = '<i class="fa-solid fa-volume-high"></i>';
  };

  window.speechSynthesis.speak(utterance);
}

// ══════════════════════════════════════════════════
//  MESSAGE SENDING & CARD RENDERING
// ══════════════════════════════════════════════════
async function sendMessage() {
  const input = document.getElementById('chat-input');
  const message = input.value.trim();
  if (!message) return;

  const quickTags = document.getElementById('chatQuickTags');
  if (quickTags) quickTags.style.display = 'none';

  appendUserMessage(message);
  input.value = '';

  const typingId = showTypingIndicator();

  try {
    const activePersona = (typeof window !== 'undefined' && window.SaralFamilyVault)
      ? window.SaralFamilyVault.toChatbotContext()
      : null;

    const historyPayload = chatHistory.slice(-6);

    const uiLang = (typeof currentLang !== 'undefined' && currentLang === 'hi') ? 'hi' : 'en';
    let preferredLang = 'auto';
    try { preferredLang = localStorage.getItem('saral_chat_lang') || 'auto'; } catch (e) {}

    const response = await fetch(`${CHAT_BACKEND_URL}/api/chatbot`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message,
        history: historyPayload,
        active_persona: activePersona,
        ui_lang: uiLang,
        preferred_lang: preferredLang
      })
    });
    const data = await response.json();
    removeTypingIndicator(typingId);

    if (data.status === 'ok' || data.reply) {
      appendBotResponse(data);
      chatHistory.push({ role: 'user', content: message });
      chatHistory.push({ role: 'model', content: data.reply || '' });
      if (chatHistory.length > 12) chatHistory = chatHistory.slice(-12);
    } else {
      appendBotSimpleMessage(data.error || "I didn't catch that. Could you please rephrase?");
    }
  } catch (err) {
    removeTypingIndicator(typingId);
    appendBotSimpleMessage("Sorry, I'm currently unable to connect to the scheme knowledge base. Please try again shortly.");
  }
}

function showTypingIndicator() {
  const container = document.getElementById('chat-messages');
  const id = 'typing-' + Date.now();
  const div = document.createElement('div');
  div.id = id;
  div.className = 'bot-msg-wrap';
  div.innerHTML = `
    <div class="bot-msg" style="padding: 10px 14px;">
      <span style="display:inline-flex;gap:4px;align-items:center;">
        <i class="fa-solid fa-circle fa-beat" style="font-size:6px;color:#FF6B00;"></i>
        <i class="fa-solid fa-circle fa-beat" style="font-size:6px;color:#FF6B00;animation-delay:0.2s;"></i>
        <i class="fa-solid fa-circle fa-beat" style="font-size:6px;color:#FF6B00;animation-delay:0.4s;"></i>
      </span>
    </div>`;
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
  return id;
}

function removeTypingIndicator(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

function appendUserMessage(text) {
  const container = document.getElementById('chat-messages');
  const div = document.createElement('div');
  div.className = 'user-msg';
  div.textContent = text;
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
}

function appendBotSimpleMessage(text) {
  const container = document.getElementById('chat-messages');
  const wrap = document.createElement('div');
  wrap.className = 'bot-msg-wrap';
  wrap.innerHTML = `
    <div class="bot-msg-header">
      <span class="bot-label">Saral Niti Sahayak</span>
      <button class="speech-btn" onclick="speakFromElement(this)" title="Listen" aria-label="Listen">
        <i class="fa-solid fa-volume-high"></i>
      </button>
    </div>
    <div class="bot-msg">${renderChatMarkdown(text)}</div>
  `;
  container.appendChild(wrap);
  scrollChatToMessageTop(container, wrap);
}

function appendBotResponse(data) {
  const container = document.getElementById('chat-messages');
  const wrap = document.createElement('div');
  wrap.className = 'bot-msg-wrap';

  const replyText = data.reply || '';
  const schemes = Array.isArray(data.matched_schemes) ? data.matched_schemes : [];
  const followups = Array.isArray(data.suggested_followups) ? data.suggested_followups : [];

  // Build scheme cards HTML
  let cardsHtml = '';
  if (schemes.length > 0) {
    cardsHtml = schemes.map(s => {
      const safeTitle = escapeChatHtml(s.title || '');
      const safeCat = escapeChatHtml(s.category || 'general');
      const safeBenefit = escapeChatHtml(formatChatBenefit(s.benefits));
      const safeUrl = sanitizeChatUrl(s.application_url);

      return `
        <div class="chat-scheme-card">
          <span class="chat-scheme-badge">${safeCat}</span>
          <div class="chat-scheme-title">${safeTitle}</div>
          <div class="chat-scheme-benefit"><i class="fa-solid fa-gift"></i> ${safeBenefit}</div>
          <div class="chat-scheme-actions">
            <a href="${safeUrl}" target="_blank" rel="noopener noreferrer" class="chat-scheme-btn">
              <span>Apply Official Portal</span>
              <i class="fa-solid fa-arrow-up-right-from-square"></i>
            </a>
          </div>
        </div>
      `;
    }).join('');
  }

  // Build follow-up chips HTML
  let followupsHtml = '';
  if (followups.length > 0) {
    followupsHtml = `
      <div class="chat-quick-tags" style="margin-top: 8px;">
        ${followups.map(f => `<button class="quick-chip" onclick="sendQuickMessage('${escapeChatHtml(f)}')">${escapeChatHtml(f)}</button>`).join('')}
      </div>
    `;
  }

  wrap.innerHTML = `
    <div class="bot-msg-header">
      <span class="bot-label">${escapeChatHtml(data.bot || 'Saral Niti Sahayak')}</span>
      <button class="speech-btn" onclick="speakFromElement(this)" title="Listen" aria-label="Listen">
        <i class="fa-solid fa-volume-high"></i>
      </button>
    </div>
    <div class="bot-msg">${renderChatMarkdown(replyText)}</div>
    ${cardsHtml}
    ${followupsHtml}
  `;

  container.appendChild(wrap);
  scrollChatToMessageTop(container, wrap);
}

// Auto-init chatbot when page loads
document.addEventListener('DOMContentLoaded', initChatbot);

function renderChatPersonaChips() {
  if (typeof window === 'undefined' || !window.SaralFamilyVault) return;
  const container = document.getElementById('chatPersonaChips');
  if (!container) return;

  const members = window.SaralFamilyVault.getMembers();
  const active = window.SaralFamilyVault.getActiveMember();

  container.innerHTML = '';
  members.forEach(m => {
    const chip = document.createElement('button');
    chip.type = 'button';
    chip.className = 'chat-persona-chip' + (m.id === active.id ? ' active' : '');
    const meta = window.SaralFamilyVault.RELATION_METADATA[m.relationship] || window.SaralFamilyVault.RELATION_METADATA.other;
    chip.innerHTML = `<span>${meta.avatar || '👤'}</span> <span>${escapeChatHtml(m.label)}</span>`;
    chip.onclick = () => {
      const prevId = window.SaralFamilyVault.getActiveMember()?.id;
      if (prevId !== m.id) {
        window.SaralFamilyVault.setActiveMember(m.id);
        appendBotSimpleMessage(
          `Switched advising context to **${escapeChatHtml(m.label)}** (${m.relationship.toUpperCase()}, ${m.state}). ` +
          `Ask me any question or scheme inquiry for ${m.gender === 'female' ? 'her' : 'him'}!`
        );
      }
    };
    container.appendChild(chip);
  });
}

// Global listeners for reactive persona updates in chatbot
if (typeof window !== 'undefined') {
  window.addEventListener('saral:active_persona_changed', function() {
    if (typeof renderChatPersonaChips === 'function') renderChatPersonaChips();
  });
  window.addEventListener('saral:family_vault_updated', function() {
    if (typeof renderChatPersonaChips === 'function') renderChatPersonaChips();
  });
}

function resetChatConversation() {
  chatHistory = [];
  const container = document.getElementById('chat-messages');
  if (!container) return;
  container.innerHTML = `
    <div class="bot-msg-wrap">
      <div class="bot-msg-header">
        <span class="bot-label">Saral Niti Sahayak</span>
        <button class="speech-btn" onclick="speakFromElement(this)" title="Listen to response" aria-label="Listen">
          <i class="fa-solid fa-volume-high"></i>
        </button>
      </div>
      <div class="bot-msg">
        Namaste! Started a fresh conversation. Ask me about any central or state government scheme, eligibility, or benefits!
      </div>
    </div>
    <div class="chat-quick-tags" id="chatQuickTags">
      <button class="quick-chip" onclick="sendQuickMessage('PM-KISAN eligibility for farmers')"><i class="fa-solid fa-seedling"></i> PM-KISAN Farmer Support</button>
      <button class="quick-chip" onclick="sendQuickMessage('Ayushman Bharat free health card')"><i class="fa-solid fa-heart-pulse"></i> Ayushman ₹5 Lakh Health Cover</button>
      <button class="quick-chip" onclick="sendQuickMessage('Post-matric scholarships for SC ST OBC students')"><i class="fa-solid fa-graduation-cap"></i> Scholarships for Students</button>
      <button class="quick-chip" onclick="sendQuickMessage('Kutcha makan ke liye PM Awas Yojana')"><i class="fa-solid fa-house"></i> PM Awas Housing Scheme</button>
    </div>
  `;
  const input = document.getElementById('chat-input');
  if (input) input.focus();
}


// ══════════════════════════════════════════════════
//  ACCESSIBILITY CO-PILOT (QUICK-TAP SLOT CHIPS)
// ══════════════════════════════════════════════════
const copilotState = { role: '', category: '', need: '' };

function toggleCopilotMode() {
  const bar = document.getElementById('copilotSlotBar');
  const btn = document.getElementById('chatCopilotBtn');
  if (!bar) return;
  const isOpen = bar.style.display !== 'none';
  bar.style.display = isOpen ? 'none' : 'block';
  if (btn) btn.classList.toggle('active', !isOpen);
  if (!isOpen) renderCopilotChips();
}

function renderCopilotChips() {
  const container = document.getElementById('copilotChipsContainer');
  const titleEl = document.getElementById('copilotGuideTitle');
  const goLabel = document.getElementById('copilotGoLabel');
  if (!container) return;

  const isHi = (typeof currentLang !== 'undefined' ? currentLang : localStorage.getItem('saral_language')) === 'hi';
  if (titleEl) titleEl.textContent = isHi ? '🧭 बिना टाइप किए चुनें:' : '🧭 Tap options (no typing needed):';
  if (goLabel) goLabel.textContent = isHi ? 'योजना खोजें' : 'Find Schemes';

  const chips = [
    { group: 'role', val: 'farmer', en: '🌾 Farmer', hi: '🌾 किसान' },
    { group: 'role', val: 'student', en: '🎓 Student', hi: '🎓 छात्र' },
    { group: 'role', val: 'women', en: '👩 Woman', hi: '👩 महिला' },
    { group: 'role', val: 'senior citizen', en: '👴 Senior', hi: '👴 वरिष्ठ' },
    { group: 'category', val: 'SC', en: 'SC', hi: 'SC' },
    { group: 'category', val: 'ST', en: 'ST', hi: 'ST' },
    { group: 'category', val: 'OBC', en: 'OBC', hi: 'OBC' },
    { group: 'need', val: 'pension', en: '💰 Pension/Cash', hi: '💰 पेंशन/राशि' },
    { group: 'need', val: 'health', en: '🏥 Health', hi: '🏥 स्वास्थ्य' },
    { group: 'need', val: 'housing', en: '🏠 House', hi: '🏠 आवास' },
    { group: 'need', val: 'scholarship', en: '📚 Scholarship', hi: '📚 छात्रवृत्ति' },
    { group: 'need', val: 'loan', en: '💳 Loan', hi: '💳 लोन' }
  ];

  container.innerHTML = '';
  chips.forEach(c => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'copilot-chip' + (copilotState[c.group] === c.val ? ' selected' : '');
    btn.textContent = isHi ? c.hi : c.en;
    btn.onclick = () => {
      copilotState[c.group] = (copilotState[c.group] === c.val) ? '' : c.val;
      renderCopilotChips();
    };
    container.appendChild(btn);
  });
}

function submitCopilotQuery() {
  const isHi = (typeof currentLang !== 'undefined' ? currentLang : localStorage.getItem('saral_language')) === 'hi';
  const parts = [];
  if (isHi) {
    if (copilotState.role) parts.push(copilotState.role === 'farmer' ? 'किसान' : copilotState.role === 'student' ? 'छात्र' : copilotState.role === 'women' ? 'महिला' : 'वरिष्ठ नागरिक');
    if (copilotState.category) parts.push(copilotState.category + ' श्रेणी');
    if (copilotState.need) parts.push(copilotState.need === 'pension' ? 'पेंशन' : copilotState.need === 'health' ? 'स्वास्थ्य' : copilotState.need === 'housing' ? 'आवास' : copilotState.need === 'scholarship' ? 'छात्रवृत्ति' : 'लोन');
  } else {
    if (copilotState.role) parts.push(copilotState.role);
    if (copilotState.category) parts.push(copilotState.category + ' category');
    if (copilotState.need) parts.push(copilotState.need + ' schemes');
  }
  const query = parts.length > 0
    ? (isHi ? `मैं ${parts.join(', ')} के लिए सरकारी योजना जानना चाहता हूँ` : `Show schemes for ${parts.join(', ')}`)
    : (isHi ? 'प्रमुख सरकारी योजनाएं बताएं' : 'Show top government welfare schemes');

  const input = document.getElementById('chat-input');
  if (input) input.value = query;
  sendMessage();
}

if (typeof window !== 'undefined') {
  window.addEventListener('saralLanguageChange', () => {
    const bar = document.getElementById('copilotSlotBar');
    if (bar && bar.style.display !== 'none') renderCopilotChips();
  });
}
