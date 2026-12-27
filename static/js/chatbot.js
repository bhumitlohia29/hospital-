const toggle = document.getElementById('chatbot-toggle');
const win = document.getElementById('chatbot-window');
const closeBtn = document.getElementById('chatbot-close');
if (toggle) toggle.addEventListener('click', () => {
  win.style.display = win.style.display === 'none' ? 'flex' : 'none';
  if (win.style.display === 'flex') document.getElementById('chatbot-input')?.focus();
});
if (closeBtn) closeBtn.addEventListener('click', () => { win.style.display = 'none'; });
document.getElementById('chatbot-input')?.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') sendChatMessage();
});
// suggestions
document.querySelectorAll('.suggestion-chip').forEach(ch => {
  ch.addEventListener('click', () => {
    const txt = ch.dataset.msg || ch.textContent;
    const inp = document.getElementById('chatbot-input');
    inp.value = txt;
    sendChatMessage();
  });
});

function appendMsg(text, cls) {
  const box = document.getElementById('chatbot-messages');
  const d = document.createElement('div');
  d.className = cls;
  d.textContent = text;
  box.appendChild(d);
  box.scrollTop = box.scrollHeight;
  // voice output for bot
  if (cls === 'msg-bot' && voiceEnabled) {
    speakText(text);
  }
}

let voiceEnabled = false;
const speakerBtn = document.getElementById('voice-speaker-toggle');
if (speakerBtn) {
  speakerBtn.textContent = '🔇 Off';
  try { speechSynthesis.cancel(); } catch (e) { }
  speakerBtn.addEventListener('click', () => {
    voiceEnabled = !voiceEnabled;
    speakerBtn.textContent = voiceEnabled ? '🔊 On' : '🔇 Off';
    if (!voiceEnabled) speechSynthesis.cancel();
    else {
      // user gesture required - speak test not needed
    }
  });
}

function detectLang(text) {
  return /[\u0900-\u097F]/.test(text) ? 'hi-IN' : 'en-IN';
}
function speakText(text) {
  try {
    if (!('speechSynthesis' in window)) return;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text.slice(0, 380));
    u.lang = detectLang(text);
    u.rate = 0.95;
    // pick Hindi voice if available
    const voices = speechSynthesis.getVoices();
    const preferred = voices.find(v => v.lang === u.lang) || voices.find(v => v.lang.startsWith(u.lang.slice(0, 2)));
    if (preferred) u.voice = preferred;
    speechSynthesis.speak(u);
  } catch (e) { }
}
if ('speechSynthesis' in window) {
  speechSynthesis.onvoiceschanged = () => { speechSynthesis.getVoices(); };
}

// Voice input (Web Speech API)
const voiceBtn = document.getElementById('voice-btn');
const voiceStatus = document.getElementById('voice-status');
let recognition = null;
let isListening = false;
function initRecognition() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    if (voiceBtn) voiceBtn.style.display = 'none';
    if (voiceStatus) voiceStatus.textContent = 'Voice not supported';
    return null;
  }
  const rec = new SR();
  rec.continuous = false;
  rec.interimResults = false;
  rec.maxAlternatives = 1;
  rec.lang = 'en-IN';
  rec.onstart = () => {
    isListening = true;
    voiceBtn.classList.add('listening');
    voiceBtn.innerHTML = '<i class="fa fa-stop"></i>';
    if (voiceStatus) voiceStatus.textContent = '🎤 Listening...';
  };
  rec.onend = () => {
    isListening = false;
    voiceBtn.classList.remove('listening');
    voiceBtn.innerHTML = '<i class="fa fa-microphone"></i>';
    if (voiceStatus) voiceStatus.textContent = '🎤 Tap the microphone to speak';
  };
  rec.onerror = (e) => {
    isListening = false;
    voiceBtn.classList.remove('listening');
    if (voiceStatus) voiceStatus.textContent = 'Mic error: ' + (e.error || '');
  };
  rec.onresult = (e) => {
    const t = e.results[0][0].transcript;
    const inp = document.getElementById('chatbot-input');
    inp.value = t;
    if (voiceStatus) voiceStatus.textContent = '✅ "' + t.slice(0, 30) + '"';
    // auto send after voice
    setTimeout(() => sendChatMessage(), 400);
  };
  return rec;
}
recognition = initRecognition();
if (voiceBtn) {
  voiceBtn.addEventListener('click', () => {
    if (!recognition) {
      // try English fallback
      const SR2 = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR2) { alert('Voice not supported in this browser. Use Chrome.'); return; }
      recognition = initRecognition();
      if (!recognition) return;
    }
    if (isListening) {
      try { recognition.stop(); } catch (e) { }
    } else {
      // toggle lang attempt: if last input was English, use en-IN else hi-IN
      const last = document.getElementById('chatbot-input').value;
      recognition.lang = /[\u0900-\u097F]/.test(last) ? 'hi-IN' : 'hi-IN'; // keep hi-IN (supports both)
      try { recognition.start(); } catch (e) { console.warn(e); }
    }
  });
}

// persistent history (localStorage) + context
const CHAT_KEY = 'hospital_chat_history';
function loadHistory() {
  try {
    const h = JSON.parse(localStorage.getItem(CHAT_KEY) || '[]');
    h.slice(-12).forEach(m => appendMsg(m.text, m.cls));
  } catch (e) { }
}
function saveHistory(txt, cls) {
  try {
    const arr = JSON.parse(localStorage.getItem(CHAT_KEY) || '[]');
    arr.push({ text: txt, cls, t: Date.now() });
    localStorage.setItem(CHAT_KEY, JSON.stringify(arr.slice(-30)));
  } catch (e) { }
}
loadHistory();
const origAppend = appendMsg;
appendMsg = function (t, c) {
  origAppend(t, c);
  if (t !== 'Typing...') saveHistory(t, c);
  // gsap animate new bubble
  const box = document.getElementById('chatbot-messages');
  const last = box.lastElementChild;
  if (last && window.gsap) {
    gsap.from(last, { y: 8, opacity: 0, scale: .98, duration: .25, ease: 'power2.out' });
  }
}
// enhance open animation
if (toggle) {
  const _old = toggle.onclick;
  toggle.addEventListener('click', () => {
    if (win.style.display === 'flex' && window.gsap) { gsap.from('#chatbot-window', { y: 16, opacity: 0, scale: .98, duration: .28, ease: 'power2.out' }); }
  });
}

async function sendChatMessage() {
  const inp = document.getElementById('chatbot-input');
  const message = inp.value.trim();
  if (!message) return;
  appendMsg(message, 'msg-user');
  inp.value = '';
  appendMsg('Typing...', 'msg-bot');
  try {
    // send last 6 turns as context
    let history = [];
    try { history = JSON.parse(localStorage.getItem(CHAT_KEY) || '[]').slice(-12).map(x => ({ role: x.cls === 'msg-user' ? 'user' : 'assistant', content: x.text })).filter(x => x.content !== 'Typing...'); } catch (e) { }
    const r = await fetch('/api/chatbot/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCookie('csrftoken') },
      body: JSON.stringify({ message, history: history.slice(-8) })
    });
    const data = await r.json();
    document.querySelector('#chatbot-messages .msg-bot:last-child')?.remove();
    // remove the typing placeholder from storage
    try { const a = JSON.parse(localStorage.getItem(CHAT_KEY) || '[]'); if (a.length && a[a.length - 1].text === 'Typing...') { a.pop(); localStorage.setItem(CHAT_KEY, JSON.stringify(a)); } } catch (e) { }
    appendMsg(data.response || 'Sorry, no answer.', 'msg-bot');
  } catch (e) {
    document.querySelector('#chatbot-messages .msg-bot:last-child')?.remove();
    try { const a = JSON.parse(localStorage.getItem(CHAT_KEY) || '[]'); if (a.length && a[a.length - 1].text === 'Typing...') { a.pop(); localStorage.setItem(CHAT_KEY, JSON.stringify(a)); } } catch (e) { }
    appendMsg('Network error. Try again.', 'msg-bot');
  }
}
document.getElementById('chatbot-clear')?.addEventListener('click', () => { localStorage.removeItem(CHAT_KEY); document.getElementById('chatbot-messages').innerHTML = ''; });
