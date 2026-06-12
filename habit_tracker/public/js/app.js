// App bootstrap: global state, view routing, keyboard shortcuts, confetti.
'use strict';

let state = null;
let currentDataPath = null;
let currentView = 'today';

const VIEW_RENDERERS = {
  today: renderToday,
  week: renderWeek,
  stats: renderStats,
  manage: renderManage,
  settings: renderSettings,
};

function applyTheme() {
  document.documentElement.dataset.theme = state.settings.theme || 'midnight';
}

// Persist state and (by default) re-render so derived UI stays in sync.
// Achievements are evaluated first so newly earned badges land in the same save.
function persist(rerender = true) {
  const fresh = typeof unlockAchievements === 'function' ? unlockAchievements() : [];
  API.save(state);
  if (rerender) renderView();
  fresh.slice(0, 3).forEach((a, i) =>
    setTimeout(() => toast(`🏅 Achievement unlocked: ${a.emoji} ${a.name}`), i * 2300));
}

function renderView() {
  const root = document.getElementById('view');
  root.innerHTML = '';
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('active', t.dataset.view === currentView));
  VIEW_RENDERERS[currentView](root);
}

function switchView(view) {
  currentView = view;
  renderView();
}

// ---------------- Modal ----------------

function openModal() {
  const rootEl = document.getElementById('modal-root');
  rootEl.innerHTML = '<div class="modal-backdrop"><div class="modal"></div></div>';
  rootEl.querySelector('.modal-backdrop').addEventListener('click', e => {
    if (e.target.classList.contains('modal-backdrop')) closeModal();
  });
  return rootEl.querySelector('.modal');
}

function closeModal() {
  document.getElementById('modal-root').innerHTML = '';
}

// ---------------- Toast ----------------

let toastTimer = null;

function toast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 2200);
}

// ---------------- Confetti ----------------

function confettiBurst() {
  const canvas = document.getElementById('confetti');
  const ctx = canvas.getContext('2d');
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
  const colors = ['#7c8cff', '#4ade80', '#fbbf24', '#fb923c', '#f472b6', '#2dd4bf'];
  const parts = Array.from({ length: 120 }, () => ({
    x: canvas.width / 2,
    y: canvas.height / 2.5,
    vx: (Math.random() - 0.5) * 14,
    vy: Math.random() * -12 - 3,
    size: Math.random() * 7 + 3,
    color: colors[Math.floor(Math.random() * colors.length)],
    rot: Math.random() * Math.PI,
    vr: (Math.random() - 0.5) * 0.3,
  }));
  let frames = 0;
  (function tick() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (const p of parts) {
      p.x += p.vx;
      p.y += p.vy;
      p.vy += 0.35;
      p.rot += p.vr;
      ctx.save();
      ctx.translate(p.x, p.y);
      ctx.rotate(p.rot);
      ctx.fillStyle = p.color;
      ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size * 0.6);
      ctx.restore();
    }
    if (++frames < 110) requestAnimationFrame(tick);
    else ctx.clearRect(0, 0, canvas.width, canvas.height);
  })();
  toast('🎉 All habits done today!');
}

// ---------------- Keyboard shortcuts ----------------

document.addEventListener('keydown', e => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  const tag = (document.activeElement || {}).tagName;
  if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
  if (document.querySelector('.modal-backdrop')) {
    if (e.key === 'Escape') closeModal();
    return;
  }

  const viewKeys = { t: 'today', w: 'week', s: 'stats', m: 'manage', g: 'settings' };
  if (viewKeys[e.key]) return switchView(viewKeys[e.key]);

  if (currentView === 'today' && e.key >= '1' && e.key <= '9') {
    const today = new Date();
    const habits = activeHabits().filter(h => isScheduled(h, today) || (h.frequency || {}).type === 'timesPerWeek');
    const habit = habits[Number(e.key) - 1];
    if (habit) {
      const wasAllDone = allDoneToday();
      toggleHabit(todayKey(), habit);
      if (!wasAllDone && allDoneToday()) confettiBurst();
    }
  }
});

// ---------------- Init ----------------

async function init() {
  document.getElementById('today-date').textContent =
    new Date().toLocaleDateString('en', { weekday: 'long', month: 'long', day: 'numeric' });

  document.querySelectorAll('.tab').forEach(tab =>
    tab.addEventListener('click', () => switchView(tab.dataset.view)));

  try {
    const { data, dataPath } = await API.load();
    state = data;
    currentDataPath = dataPath;
    if (!state.settings) state.settings = { theme: 'midnight', weekStartsOn: 1 };
    if (state.settings.weekStartsOn === undefined) state.settings.weekStartsOn = 1;
    if (!state.entries) state.entries = {};
    if (!state.habits) state.habits = [];
    if (!state.unlocked) state.unlocked = {};
  } catch (e) {
    document.getElementById('view').innerHTML =
      `<div class="empty-state card"><div class="big">⚠️</div><p>Could not reach the local server.</p><p class="small muted">${esc(e.message)}</p></div>`;
    return;
  }

  applyTheme();
  applyBackground();
  startReminderLoop();
  renderView();

  // Re-render when the day rolls over while the tab stays open.
  let lastDay = todayKey();
  setInterval(() => {
    if (todayKey() !== lastDay) {
      lastDay = todayKey();
      renderView();
    }
  }, 60_000);

  // Flush pending saves when the tab closes.
  window.addEventListener('beforeunload', () => {
    if (API._saveTimer) {
      clearTimeout(API._saveTimer);
      navigator.sendBeacon && fetch('/api/data', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(state),
        keepalive: true,
      });
    }
  });
}

init();
