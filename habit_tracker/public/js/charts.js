// Date helpers, scheduling/streak math, and hand-rolled SVG charts.
'use strict';

// ---------- Dates (all local-timezone) ----------

function dateKey(d) {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

function parseKey(key) {
  const [y, m, d] = key.split('-').map(Number);
  return new Date(y, m - 1, d);
}

function addDays(d, n) {
  const x = new Date(d);
  x.setDate(x.getDate() + n);
  return x;
}

function todayKey() { return dateKey(new Date()); }

// Start of the week containing d, respecting settings.weekStartsOn (0=Sun, 1=Mon).
function weekStart(d, weekStartsOn) {
  const x = new Date(d);
  const diff = (x.getDay() - weekStartsOn + 7) % 7;
  x.setDate(x.getDate() - diff);
  x.setHours(0, 0, 0, 0);
  return x;
}

// ---------- Scheduling & completion ----------

function isScheduled(habit, date) {
  const f = habit.frequency || { type: 'daily' };
  if (f.type === 'daily') return true;
  if (f.type === 'weekdays') return f.days.includes(date.getDay());
  return true; // timesPerWeek: any day can count
}

function entryFor(state, key, habitId) {
  return (state.entries[key] || {})[habitId];
}

function isDone(habit, entry) {
  if (!entry) return false;
  if (habit.goal && habit.goal.type === 'quantity') {
    return (entry.value || 0) >= habit.goal.target;
  }
  return !!entry.done;
}

// Days completed within the week containing `date` (for timesPerWeek habits).
function weekDoneCount(state, habit, date, weekStartsOn) {
  const start = weekStart(date, weekStartsOn);
  let count = 0;
  for (let i = 0; i < 7; i++) {
    if (isDone(habit, entryFor(state, dateKey(addDays(start, i)), habit.id))) count++;
  }
  return count;
}

// ---------- Streaks ----------
// Daily/weekdays: consecutive scheduled days done, walking back from today.
// An incomplete *today* doesn't break the streak (it's still pending).
// timesPerWeek: consecutive weeks meeting the target; current week is pending.

function currentStreak(state, habit, weekStartsOn) {
  const f = habit.frequency || { type: 'daily' };
  const today = new Date();
  today.setHours(0, 0, 0, 0);

  if (f.type === 'timesPerWeek') {
    let streak = 0;
    let cursor = weekStart(today, weekStartsOn);
    if (weekDoneCount(state, habit, cursor, weekStartsOn) >= f.count) streak++;
    cursor = addDays(cursor, -7);
    while (weekDoneCount(state, habit, cursor, weekStartsOn) >= f.count) {
      streak++;
      cursor = addDays(cursor, -7);
      if (streak > 1000) break;
    }
    return { value: streak, unit: 'week' };
  }

  let streak = 0;
  let d = new Date(today);
  let isToday = true;
  for (let guard = 0; guard < 5000; guard++) {
    if (isScheduled(habit, d)) {
      const done = isDone(habit, entryFor(state, dateKey(d), habit.id));
      if (done) streak++;
      else if (!isToday) break; // today pending is forgiven; past miss breaks
    }
    d = addDays(d, -1);
    isToday = false;
    if (d < parseKey(habit.createdAt ? habit.createdAt.slice(0, 10) : '2000-01-01')) break;
  }
  return { value: streak, unit: 'day' };
}

function bestStreak(state, habit, weekStartsOn) {
  const f = habit.frequency || { type: 'daily' };
  const keys = Object.keys(state.entries).filter(k => isDone(habit, entryFor(state, k, habit.id))).sort();
  if (!keys.length) return { value: 0, unit: f.type === 'timesPerWeek' ? 'week' : 'day' };

  if (f.type === 'timesPerWeek') {
    let best = 0, run = 0;
    let cursor = weekStart(parseKey(keys[0]), weekStartsOn);
    const end = weekStart(new Date(), weekStartsOn);
    while (cursor <= end) {
      if (weekDoneCount(state, habit, cursor, weekStartsOn) >= f.count) { run++; best = Math.max(best, run); }
      else run = 0;
      cursor = addDays(cursor, 7);
    }
    return { value: best, unit: 'week' };
  }

  let best = 0, run = 0;
  let d = parseKey(keys[0]);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  while (d <= today) {
    if (isScheduled(habit, d)) {
      if (isDone(habit, entryFor(state, dateKey(d), habit.id))) { run++; best = Math.max(best, run); }
      else run = 0;
    }
    d = addDays(d, 1);
  }
  return { value: best, unit: 'day' };
}

// Completion % over the trailing `days` window (scheduled days only).
function completionRate(state, habit, days, weekStartsOn) {
  const f = habit.frequency || { type: 'daily' };
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const created = habit.createdAt ? parseKey(habit.createdAt.slice(0, 10)) : addDays(today, -days);

  if (f.type === 'timesPerWeek') {
    let done = 0, target = 0;
    for (let i = 0; i < days; i++) {
      const d = addDays(today, -i);
      if (d < created) break;
      if (isDone(habit, entryFor(state, dateKey(d), habit.id))) done++;
    }
    target = Math.max(1, Math.round((Math.min(days, (today - created) / 86400000 + 1) / 7) * f.count));
    return Math.min(100, Math.round((done / target) * 100));
  }

  let done = 0, scheduled = 0;
  for (let i = 0; i < days; i++) {
    const d = addDays(today, -i);
    if (d < created) break;
    if (!isScheduled(habit, d)) continue;
    scheduled++;
    if (isDone(habit, entryFor(state, dateKey(d), habit.id))) done++;
  }
  return scheduled ? Math.round((done / scheduled) * 100) : 0;
}

// Per-weekday completion counts across all habits → [{day, done}]
function weekdayBreakdown(state, habits) {
  const counts = [0, 0, 0, 0, 0, 0, 0];
  for (const [key, dayEntries] of Object.entries(state.entries)) {
    const dow = parseKey(key).getDay();
    for (const habit of habits) {
      if (isDone(habit, dayEntries[habit.id])) counts[dow]++;
    }
  }
  return counts;
}

// ---------- SVG charts ----------

const SVG_NS = 'http://www.w3.org/2000/svg';

function svgEl(tag, attrs) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  return el;
}

// GitHub-style heatmap for the trailing 365 days.
function renderHeatmap(state, habit, weekStartsOn) {
  const cell = 11, gap = 3, weeks = 53;
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const gridEnd = addDays(weekStart(today, weekStartsOn), 6);
  const gridStart = addDays(gridEnd, -(weeks * 7 - 1));

  const width = weeks * (cell + gap) + 30;
  const height = 7 * (cell + gap) + 18;
  const svg = svgEl('svg', { width, height, viewBox: `0 0 ${width} ${height}` });

  const dayNames = ['S', 'M', 'T', 'W', 'T', 'F', 'S'];
  for (let r = 0; r < 7; r++) {
    if (r % 2 === 0) continue;
    const dow = (weekStartsOn + r) % 7;
    const label = svgEl('text', { x: 0, y: 16 + r * (cell + gap) + cell - 2, 'font-size': 9, fill: 'var(--text-dim)' });
    label.textContent = dayNames[dow];
    svg.appendChild(label);
  }

  let lastMonth = -1;
  for (let w = 0; w < weeks; w++) {
    for (let r = 0; r < 7; r++) {
      const d = addDays(gridStart, w * 7 + r);
      if (d > today) continue;
      const key = dateKey(d);
      const entry = entryFor(state, key, habit.id);
      const done = isDone(habit, entry);

      let fill = 'var(--heat-0)';
      let opacity = 1;
      if (done) {
        fill = habit.color;
      } else if (entry && habit.goal && habit.goal.type === 'quantity' && entry.value > 0) {
        fill = habit.color;
        opacity = Math.max(0.25, Math.min(0.7, entry.value / habit.goal.target));
      }

      const rect = svgEl('rect', {
        x: 14 + w * (cell + gap),
        y: 14 + r * (cell + gap),
        width: cell, height: cell, rx: 2.5,
        fill, opacity,
      });
      const title = svgEl('title', {});
      title.textContent = `${key}${done ? ' ✓' : entry && entry.value ? ` — ${entry.value}/${habit.goal.target}` : ''}`;
      rect.appendChild(title);
      svg.appendChild(rect);

      if (r === 0 && d.getMonth() !== lastMonth && d.getDate() <= 14) {
        lastMonth = d.getMonth();
        const label = svgEl('text', { x: 14 + w * (cell + gap), y: 9, 'font-size': 9, fill: 'var(--text-dim)' });
        label.textContent = d.toLocaleString('en', { month: 'short' });
        svg.appendChild(label);
      }
    }
  }
  return svg;
}

// Small horizontal bar chart for weekday breakdown.
function renderWeekdayBars(counts) {
  const max = Math.max(1, ...counts);
  const names = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  const barH = 16, gap = 8, labelW = 36, width = 320;
  const height = 7 * (barH + gap);
  const svg = svgEl('svg', { width: '100%', height, viewBox: `0 0 ${width} ${height}`, preserveAspectRatio: 'xMinYMin meet' });
  counts.forEach((c, i) => {
    const y = i * (barH + gap);
    const label = svgEl('text', { x: 0, y: y + barH - 4, 'font-size': 11, 'font-weight': 600, fill: 'var(--text-dim)' });
    label.textContent = names[i];
    svg.appendChild(label);
    svg.appendChild(svgEl('rect', { x: labelW, y, width: Math.max(2, (c / max) * (width - labelW - 40)), height: barH, rx: 4, fill: 'var(--accent)' }));
    const val = svgEl('text', { x: labelW + Math.max(2, (c / max) * (width - labelW - 40)) + 6, y: y + barH - 4, 'font-size': 11, fill: 'var(--text-dim)' });
    val.textContent = c;
    svg.appendChild(val);
  });
  return svg;
}
