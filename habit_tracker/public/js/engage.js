// Engagement layer: daily quotes, achievements + XP levels, share cards,
// reminder notifications, and the photo-personalization helper.
// Pure functions read the global `state` (app.js); nothing here writes to it
// except unlockAchievements(), which records newly earned badge ids.
'use strict';

// ---------------- Daily quote ----------------

const QUOTES = [
  ['We are what we repeatedly do. Excellence, then, is not an act, but a habit.', 'Will Durant'],
  ['Motivation is what gets you started. Habit is what keeps you going.', 'Jim Ryun'],
  ['Success is the sum of small efforts, repeated day in and day out.', 'Robert Collier'],
  ['You do not rise to the level of your goals. You fall to the level of your systems.', 'James Clear'],
  ['Small daily improvements over time lead to stunning results.', 'Robin Sharma'],
  ['The secret of getting ahead is getting started.', 'Mark Twain'],
  ['Habits are the compound interest of self-improvement.', 'James Clear'],
  ['It is not what we do once in a while that shapes our lives, but what we do consistently.', 'Tony Robbins'],
  ['First we make our habits, then our habits make us.', 'Charles C. Noble'],
  ['A journey of a thousand miles begins with a single step.', 'Lao Tzu'],
  ['Discipline is choosing between what you want now and what you want most.', 'Abraham Lincoln'],
  ['Don’t watch the clock; do what it does. Keep going.', 'Sam Levenson'],
  ['Every action you take is a vote for the type of person you wish to become.', 'James Clear'],
  ['The chains of habit are too weak to be felt until they are too strong to be broken.', 'Samuel Johnson'],
  ['Well begun is half done.', 'Aristotle'],
  ['How you do anything is how you do everything.', 'Martha Beck'],
  ['You’ll never change your life until you change something you do daily.', 'John C. Maxwell'],
  ['Lose an hour in the morning, and you will spend all day looking for it.', 'Richard Whately'],
  ['What you do every day matters more than what you do once in a while.', 'Gretchen Rubin'],
  ['Quality is not an act, it is a habit.', 'Aristotle'],
  ['The best way to predict your future is to create it.', 'Peter Drucker'],
  ['Great things are done by a series of small things brought together.', 'Vincent Van Gogh'],
  ['It always seems impossible until it’s done.', 'Nelson Mandela'],
  ['Action is the foundational key to all success.', 'Pablo Picasso'],
  ['A year from now you may wish you had started today.', 'Karen Lamb'],
  ['Either you run the day or the day runs you.', 'Jim Rohn'],
  ['Strive for progress, not perfection.', 'David Perlmutter'],
  ['The difference between who you are and who you want to be is what you do.', 'Bill Phillips'],
];

// Same quote for the whole day, different the next.
function quoteOfTheDay() {
  const key = todayKey();
  let hash = 0;
  for (let i = 0; i < key.length; i++) hash = (hash * 31 + key.charCodeAt(i)) >>> 0;
  return QUOTES[hash % QUOTES.length];
}

function greetingText() {
  const h = new Date().getHours();
  const part = h < 5 ? 'Up late' : h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening';
  const name = (state.settings.userName || '').trim();
  return name ? `${part}, ${name}` : part;
}

// ---------------- Metrics shared by XP + achievements ----------------

function totalCheckins() {
  const habits = state.habits;
  let n = 0;
  for (const day of Object.values(state.entries)) {
    for (const h of habits) if (day[h.id] && isDone(h, day[h.id])) n++;
  }
  return n;
}

// Days where every habit scheduled that day was completed.
function perfectDays() {
  const habits = activeHabits();
  if (!habits.length) return 0;
  let n = 0;
  for (const [key, day] of Object.entries(state.entries)) {
    const date = parseKey(key);
    const due = habits.filter(h => isScheduled(h, date) && (h.frequency || {}).type !== 'timesPerWeek');
    if (due.length && due.every(h => isDone(h, day[h.id]))) n++;
  }
  return n;
}

function dayNotesCount() {
  return Object.values(state.entries).filter(d => d._note).length;
}

// Longest streak across habits, normalized to days (week streaks count ×7).
function longestStreakDays() {
  const ws = state.settings.weekStartsOn;
  return activeHabits().reduce((max, h) => {
    const s = bestStreak(state, h, ws);
    return Math.max(max, s.unit === 'week' ? s.value * 7 : s.value);
  }, 0);
}

// ---------------- XP & levels ----------------

function xpTotal() {
  return totalCheckins() * 10 + perfectDays() * 25;
}

// Level n needs 50·n² XP total — early levels come fast, later ones slower.
function levelInfo() {
  const xp = xpTotal();
  const level = Math.floor(Math.sqrt(xp / 50)) + 1;
  const floor = 50 * (level - 1) * (level - 1);
  const ceil = 50 * level * level;
  return { xp, level, pct: Math.min(100, Math.round(((xp - floor) / (ceil - floor)) * 100)), next: ceil };
}

// ---------------- Achievements ----------------

const ACHIEVEMENTS = [
  { id: 'first_step', emoji: '🌱', name: 'First step', desc: 'Complete your first habit', test: () => totalCheckins() >= 1 },
  { id: 'ten_checkins', emoji: '✨', name: 'Warming up', desc: '10 total check-ins', test: () => totalCheckins() >= 10 },
  { id: 'hundred_checkins', emoji: '💯', name: 'Century', desc: '100 total check-ins', test: () => totalCheckins() >= 100 },
  { id: 'five_hundred', emoji: '🚀', name: 'Unstoppable', desc: '500 total check-ins', test: () => totalCheckins() >= 500 },
  { id: 'thousand', emoji: '👑', name: 'Legend', desc: '1000 total check-ins', test: () => totalCheckins() >= 1000 },
  { id: 'streak_7', emoji: '🔥', name: 'On fire', desc: '7-day streak on any habit', test: () => longestStreakDays() >= 7 },
  { id: 'streak_30', emoji: '⚡', name: 'Habit formed', desc: '30-day streak on any habit', test: () => longestStreakDays() >= 30 },
  { id: 'streak_100', emoji: '🏆', name: 'Iron will', desc: '100-day streak on any habit', test: () => longestStreakDays() >= 100 },
  { id: 'perfect_day', emoji: '🌟', name: 'Perfect day', desc: 'Finish every habit in one day', test: () => perfectDays() >= 1 },
  { id: 'perfect_10', emoji: '🌈', name: 'Perfect ten', desc: '10 perfect days', test: () => perfectDays() >= 10 },
  { id: 'perfect_50', emoji: '💎', name: 'Diamond days', desc: '50 perfect days', test: () => perfectDays() >= 50 },
  { id: 'collector', emoji: '📚', name: 'Collector', desc: 'Track 5 habits at once', test: () => activeHabits().length >= 5 },
  { id: 'journaler', emoji: '📝', name: 'Journaler', desc: 'Write 10 day notes', test: () => dayNotesCount() >= 10 },
];

// Records newly earned badges in state.unlocked; returns them for toasting.
// Caller is responsible for persisting.
function unlockAchievements() {
  if (!state.unlocked) state.unlocked = {};
  const fresh = [];
  for (const a of ACHIEVEMENTS) {
    if (!state.unlocked[a.id] && a.test()) {
      state.unlocked[a.id] = todayKey();
      fresh.push(a);
    }
  }
  return fresh;
}

// ---------------- Share card ----------------

// Renders a 1080×1080 share image for a habit and shares/downloads it.
async function shareHabitCard(habit) {
  const ws = state.settings.weekStartsOn;
  const streak = currentStreak(state, habit, ws);
  const rate30 = completionRate(state, habit, 30, ws);

  const c = document.createElement('canvas');
  c.width = 1080; c.height = 1080;
  const ctx = c.getContext('2d');

  const grad = ctx.createLinearGradient(0, 0, 1080, 1080);
  grad.addColorStop(0, habit.color || '#7c8cff');
  grad.addColorStop(1, '#14122b');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 1080, 1080);

  ctx.fillStyle = 'rgba(255,255,255,0.10)';
  roundRect(ctx, 70, 70, 940, 940, 56);
  ctx.fill();

  ctx.textAlign = 'center';
  ctx.fillStyle = '#fff';
  ctx.font = '200px -apple-system, "Segoe UI Emoji", sans-serif';
  ctx.fillText(habit.emoji, 540, 360);
  ctx.font = '800 72px -apple-system, "Segoe UI", Roboto, sans-serif';
  fitText(ctx, habit.name, 540, 480, 860, 72);
  ctx.font = '700 96px -apple-system, "Segoe UI", Roboto, sans-serif';
  ctx.fillText(`🔥 ${streak.value} ${streak.unit}${streak.value !== 1 ? 's' : ''}`, 540, 640);
  ctx.font = '600 44px -apple-system, "Segoe UI", Roboto, sans-serif';
  ctx.fillStyle = 'rgba(255,255,255,0.85)';
  ctx.fillText(`${rate30}% consistent over the last 30 days`, 540, 720);

  // Last 8 weeks as a dot grid
  const start = addDays(weekStart(new Date(), ws), -49);
  const tKey = todayKey();
  for (let w = 0; w < 8; w++) {
    for (let d = 0; d < 7; d++) {
      const day = addDays(start, w * 7 + d);
      const k = dateKey(day);
      if (k > tKey) continue;
      const done = isDone(habit, entryFor(state, k, habit.id));
      ctx.fillStyle = done ? '#ffffff' : 'rgba(255,255,255,0.18)';
      ctx.beginPath();
      ctx.arc(316 + w * 64, 756 + d * 32, 13, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  ctx.fillStyle = 'rgba(255,255,255,0.7)';
  ctx.font = '600 36px -apple-system, "Segoe UI", Roboto, sans-serif';
  ctx.fillText('Habit Tracker · habit-tracker-roan-three.vercel.app', 540, 990);

  const blob = await new Promise(r => c.toBlob(r, 'image/png'));
  const file = new File([blob], `${habit.name.replace(/\W+/g, '-')}-streak.png`, { type: 'image/png' });
  if (navigator.canShare && navigator.canShare({ files: [file] })) {
    try { await navigator.share({ files: [file], title: 'My habit streak' }); return; } catch { /* user cancelled */ }
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = file.name;
  a.click();
  URL.revokeObjectURL(a.href);
  toast('🖼️ Streak card saved');
}

function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

// Shrinks the font until the text fits maxWidth, then draws it.
function fitText(ctx, text, x, y, maxWidth, startPx) {
  let px = startPx;
  ctx.font = ctx.font.replace(/\d+px/, startPx + 'px');
  while (ctx.measureText(text).width > maxWidth && px > 28) {
    px -= 4;
    ctx.font = ctx.font.replace(/\d+px/, px + 'px');
  }
  ctx.fillText(text, x, y);
}

// ---------------- Reminders ----------------

const _firedReminders = new Set(); // "YYYY-MM-DD HH:MM habitId" fired this session

function startReminderLoop() {
  setInterval(checkReminders, 30_000);
  checkReminders();
}

function checkReminders() {
  const now = new Date();
  const hhmm = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
  const key = todayKey();
  for (const habit of activeHabits()) {
    if (!habit.reminder || habit.reminder !== hhmm) continue;
    if (!isScheduled(habit, now) && (habit.frequency || {}).type !== 'timesPerWeek') continue;
    if (isDone(habit, entryFor(state, key, habit.id))) continue;
    const fireKey = `${key} ${hhmm} ${habit.id}`;
    if (_firedReminders.has(fireKey)) continue;
    _firedReminders.add(fireKey);
    notifyHabit(habit);
  }
}

function notifyHabit(habit) {
  const body = `${habit.emoji} Time for "${habit.name}" — keep the streak alive!`;
  if ('Notification' in window && Notification.permission === 'granted') {
    try {
      if (navigator.serviceWorker && navigator.serviceWorker.ready) {
        navigator.serviceWorker.ready.then(reg =>
          reg.showNotification('Habit reminder', { body, icon: '/icons/icon-192.png', badge: '/icons/icon-192.png', tag: habit.id }));
        return;
      }
      new Notification('Habit reminder', { body, icon: '/icons/icon-192.png' });
      return;
    } catch { /* fall through to toast */ }
  }
  toast('⏰ ' + body);
}

async function enableNotifications() {
  if (!('Notification' in window)) { toast('Notifications not supported here'); return false; }
  const perm = await Notification.requestPermission();
  if (perm === 'granted') { toast('🔔 Reminders enabled'); return true; }
  toast('Notifications blocked — reminders will show as in-app messages');
  return false;
}

// ---------------- Photo personalization ----------------

// Reads an image file, downscales to maxDim, returns a JPEG data URL small
// enough to live inside the data file / localStorage.
function resizeImageToDataURL(file, maxDim = 1600) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    const url = URL.createObjectURL(file);
    img.onload = () => {
      URL.revokeObjectURL(url);
      const scale = Math.min(1, maxDim / Math.max(img.width, img.height));
      const c = document.createElement('canvas');
      c.width = Math.round(img.width * scale);
      c.height = Math.round(img.height * scale);
      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
      resolve(c.toDataURL('image/jpeg', 0.82));
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('Could not read that image')); };
    img.src = url;
  });
}

function applyBackground() {
  const el = document.getElementById('bg-photo');
  if (!el) return;
  const img = state.settings.backgroundImage;
  if (img) {
    el.style.backgroundImage = `url(${img})`;
    el.hidden = false;
  } else {
    el.style.backgroundImage = '';
    el.hidden = true;
  }
}
