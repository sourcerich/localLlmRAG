// rag.local — chat UI
const chat = document.getElementById('chat');
const empty = document.getElementById('empty');
const form = document.getElementById('form');
const input = document.getElementById('q');
const send = document.getElementById('send');
const statusEl = document.getElementById('status');

// ---------- helpers ----------
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function clearEmpty() {
  const e = document.getElementById('empty');
  if (e) e.remove();
}

function scrollToBottom() {
  const main = document.querySelector('main');
  main.scrollTo({ top: main.scrollHeight, behavior: 'smooth' });
}

// ---------- status ----------
async function checkStatus() {
  try {
    const res = await fetch('/api/health');
    if (!res.ok) throw new Error();
    statusEl.textContent = 'ready';
    statusEl.className = 'meta ok';
  } catch {
    statusEl.textContent = 'offline';
    statusEl.className = 'meta err';
  }
}
checkStatus();

// ---------- messages ----------
function addMessage(role, content) {
  clearEmpty();
  const wrapper = el('div', `msg ${role}`);
  wrapper.appendChild(el('div', 'role', role));
  const body = el('div', 'body', content);
  wrapper.appendChild(body);
  chat.appendChild(wrapper);
  scrollToBottom();
  return { wrapper, body };
}

function addThinking() {
  clearEmpty();
  const wrapper = el('div', 'msg assistant');
  wrapper.appendChild(el('div', 'role', 'assistant'));
  const body = el('div', 'body');
  const t = el('div', 'thinking');
  t.appendChild(el('span'));
  t.appendChild(el('span'));
  t.appendChild(el('span'));
  body.appendChild(t);
  wrapper.appendChild(body);
  chat.appendChild(wrapper);
  scrollToBottom();
  return { wrapper, body };
}

function renderSources(wrapper, sources) {
  if (!sources || sources.length === 0) return;
  const details = el('details', 'sources');
  const summary = el('summary');
  summary.textContent = `${sources.length} source${sources.length > 1 ? 's' : ''}`;
  details.appendChild(summary);

  sources.forEach((s) => {
    const box = el('div', 'source');
    const head = el('div', 'file');
    head.appendChild(el('span', null, s.file));
    if (typeof s.score === 'number') {
      head.appendChild(el('span', 'score', s.score.toFixed(3)));
    }
    box.appendChild(head);
    box.appendChild(el('div', 'snippet', s.snippet + '…'));
    details.appendChild(box);
  });

  wrapper.appendChild(details);
}

function showError(body, message) {
  body.innerHTML = '';
  body.className = 'body error';
  body.textContent = `[error] ${message}`;
}

// ---------- ask ----------
async function ask(question) {
  send.disabled = true;
  addMessage('user', question);
  const { wrapper, body } = addThinking();

  try {
    const res = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    });

    if (!res.ok) {
      const errText = await res.text();
      throw new Error(`${res.status} — ${errText}`);
    }

    const data = await res.json();
    body.innerHTML = '';
    body.textContent = data.answer;
    renderSources(wrapper, data.sources);
    scrollToBottom();
  } catch (e) {
    showError(body, e.message || 'request failed');
  } finally {
    send.disabled = false;
    input.focus();
  }
}

form.addEventListener('submit', (e) => {
  e.preventDefault();
  const q = input.value.trim();
  if (!q) return;
  input.value = '';
  ask(q);
});

// Keyboard shortcut: cmd/ctrl-k to refocus input
document.addEventListener('keydown', (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
    e.preventDefault();
    input.focus();
    input.select();
  }
});
