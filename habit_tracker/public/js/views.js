// View renderers. Each receives the root element and reads/writes the global
// `state` (defined in app.js), calling persist() after mutations.
'use strict';

function esc(s) {
  return String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function activeHabits() {
  return state.habits.filter(h => !h.archived);
}

function freqLabel(habit) {
  const f = habit.frequency || { type: 'daily' };
  if (f.type === 'daily') return 'Every day';
  if (f.type === 'weekdays') {
    const names = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    return f.days.map(d => names[d]).join(', ');
  }
  return `${f.count}× per week`;
}

function getEntry(key, habitId) {
  if (!state.entries[key]) state.entries[key] = {};
  if (!state.entries[key][habitId]) state.entries[key][habitId] = {};
  return state.entries[key][habitId];
}

function cleanupEntry(key, habitId) {
  const e = (state.entries[key] || {})[habitId];
  if (e && !e.done && !e.value && !e.note) {
    delete state.entries[key][habitId];
    if (!Object.keys(state.entries[key]).length && !(state.entries[key]._note)) delete state.entries[key];
  }
}

function toggleHabit(key, habit) {
  const entry = getEntry(key, habit.id);
  if (habit.goal && habit.goal.type === 'quantity') {
    // Toggle between 0 and target for quick complete
    entry.value = isDone(habit, entry) ? 0 : habit.goal.target;
  } else {
    entry.done = !entry.done;
  }
  cleanupEntry(key, habit.id);
  persist();
}

// ---------------- Today ----------------

function renderToday(root) {
  const key = todayKey();
  const today = new Date();
  const habits = activeHabits().filter(h => isScheduled(h, today) || (h.frequency || {}).type === 'timesPerWeek');

  if (!habits.length) {
    root.innerHTML = `
      <div class="empty-state card">
        <div class="big">🌱</div>
        <p><strong>No habits yet.</strong></p>
        <p class="small">Head to the <b>Habits</b> tab to add from 60+ presets or create your own.</p>
        <p style="margin-top:14px"><button class="btn primary" onclick="switchView('manage')">Add your first habit</button></p>
      </div>`;
    return;
  }

  const lvl = levelInfo();
  const hero = document.createElement('div');
  hero.className = 'today-hero';
  hero.innerHTML = `
    <div class="greeting">${esc(greetingText())}</div>
    <div class="level-chip" title="Next level at ${lvl.next} XP">
      <b>Lv ${lvl.level}</b>
      <span class="level-track"><span class="level-fill" style="width:${lvl.pct}%"></span></span>
      <span class="muted">${lvl.xp} XP</span>
    </div>`;
  root.appendChild(hero);

  if (state.settings.showQuote !== false) {
    const [q, author] = quoteOfTheDay();
    const qc = document.createElement('div');
    qc.className = 'quote-card';
    qc.innerHTML = `<span class="quote-text">“${esc(q)}”</span> <span class="quote-author">— ${esc(author)}</span>`;
    root.appendChild(qc);
  }

  const doneCount = habits.filter(h => isDone(h, entryFor(state, key, h.id))).length;
  const pct = Math.round((doneCount / habits.length) * 100);

  const banner = document.createElement('div');
  banner.className = 'card progress-banner';
  banner.innerHTML = `
    <div class="spread">
      <strong>${doneCount} of ${habits.length} done</strong>
      <span class="muted">${pct}%</span>
    </div>
    <div class="progress-track"><div class="progress-fill" style="width:${pct}%"></div></div>`;
  root.appendChild(banner);

  const list = document.createElement('div');
  list.className = 'habit-list';
  habits.forEach((habit, i) => list.appendChild(todayCard(habit, key, i)));
  root.appendChild(list);

  // Day note
  const noteWrap = document.createElement('div');
  noteWrap.className = 'day-note';
  const dayNote = (state.entries[key] || {})._note || '';
  noteWrap.innerHTML = `<div class="section-title">Note for today</div>`;
  const ta = document.createElement('textarea');
  ta.placeholder = 'How did today go?';
  ta.value = dayNote;
  ta.addEventListener('change', () => {
    if (!state.entries[key]) state.entries[key] = {};
    if (ta.value) state.entries[key]._note = ta.value;
    else delete state.entries[key]._note;
    persist(false);
  });
  noteWrap.appendChild(ta);
  root.appendChild(noteWrap);
}

function todayCard(habit, key, index) {
  const entry = entryFor(state, key, habit.id) || {};
  const done = isDone(habit, entry);
  const streak = currentStreak(state, habit, state.settings.weekStartsOn);
  const isQty = habit.goal && habit.goal.type === 'quantity';
  const isTPW = (habit.frequency || {}).type === 'timesPerWeek';

  const card = document.createElement('div');
  card.className = 'card habit-card' + (done ? ' done' : '');

  let sub = freqLabel(habit);
  if (habit.reminder) sub += ` · ⏰ ${habit.reminder}`;
  if (streak.value > 0) sub += ` · 🔥 ${streak.value} ${streak.unit}${streak.value > 1 ? 's' : ''}`;
  if (isTPW) {
    const wd = weekDoneCount(state, habit, new Date(), state.settings.weekStartsOn);
    sub += ` · ${wd}/${habit.frequency.count} this week`;
  }

  card.innerHTML = `
    <div class="habit-emoji" style="background:${habit.color}22">${habit.emoji}</div>
    <div class="habit-info">
      <div class="habit-name">${esc(habit.name)}</div>
      <div class="habit-sub">${esc(sub)}</div>
    </div>
    ${index < 9 ? `<span class="key-hint">${index + 1}</span>` : ''}`;

  if (isQty) {
    const stepper = document.createElement('div');
    stepper.className = 'stepper';
    const val = entry.value || 0;
    stepper.innerHTML = `
      <button data-step="-1" aria-label="decrease">−</button>
      <span class="qty">${val} / ${habit.goal.target} ${esc(habit.goal.unit || '')}</span>
      <button data-step="1" aria-label="increase">+</button>`;
    stepper.addEventListener('click', e => {
      const step = Number(e.target.dataset.step);
      if (!step) return;
      e.stopPropagation();
      const en = getEntry(key, habit.id);
      en.value = Math.max(0, (en.value || 0) + step);
      cleanupEntry(key, habit.id);
      persist();
    });
    card.appendChild(stepper);
  }

  const check = document.createElement('div');
  check.className = 'check';
  check.textContent = '✓';
  card.appendChild(check);

  card.addEventListener('click', () => {
    const wasAllDone = allDoneToday();
    toggleHabit(key, habit);
    if (!wasAllDone && allDoneToday()) confettiBurst();
  });
  return card;
}

function allDoneToday() {
  const key = todayKey();
  const today = new Date();
  const habits = activeHabits().filter(h => isScheduled(h, today) || (h.frequency || {}).type === 'timesPerWeek');
  return habits.length > 0 && habits.every(h => isDone(h, entryFor(state, key, h.id)));
}

// ---------------- Week ----------------

function renderWeek(root) {
  const habits = activeHabits();
  if (!habits.length) return renderToday(root);

  const start = weekStart(new Date(), state.settings.weekStartsOn);
  const tKey = todayKey();
  const days = [];
  for (let i = 0; i < 7; i++) days.push(addDays(start, i));

  const card = document.createElement('div');
  card.className = 'card';
  const table = document.createElement('table');
  table.className = 'week-table';

  const thead = document.createElement('tr');
  thead.innerHTML = '<th></th>' + days.map(d => {
    const k = dateKey(d);
    return `<th class="${k === tKey ? 'today-col' : ''}">${d.toLocaleString('en', { weekday: 'short' })}<br><span class="muted">${d.getDate()}</span></th>`;
  }).join('');
  table.appendChild(thead);

  for (const habit of habits) {
    const tr = document.createElement('tr');
    const label = document.createElement('td');
    label.className = 'habit-label';
    label.textContent = `${habit.emoji} ${habit.name}`;
    tr.appendChild(label);

    for (const d of days) {
      const k = dateKey(d);
      const td = document.createElement('td');
      if (k === tKey) td.className = 'today-col';
      const cell = document.createElement('div');
      const future = k > tKey;
      const scheduled = isScheduled(habit, d);
      const done = isDone(habit, entryFor(state, k, habit.id));
      cell.className = 'week-cell' + (done ? ' done' : '') + (!scheduled && (habit.frequency || {}).type === 'weekdays' ? ' not-scheduled' : '') + (future ? ' future' : '');
      if (done) {
        cell.style.background = habit.color;
        cell.textContent = '✓';
        cell.style.color = '#fff';
      }
      if (!future && (scheduled || (habit.frequency || {}).type !== 'weekdays')) {
        cell.addEventListener('click', () => toggleHabit(k, habit));
      }
      td.appendChild(cell);
      tr.appendChild(td);
    }
    table.appendChild(tr);
  }

  card.appendChild(table);
  root.appendChild(card);
  const hint = document.createElement('p');
  hint.className = 'muted small';
  hint.style.marginTop = '10px';
  hint.textContent = 'Tap any cell to toggle — including past days you forgot to log.';
  root.appendChild(hint);
}

// ---------------- Stats ----------------

function renderStats(root) {
  const habits = activeHabits();
  if (!habits.length) return renderToday(root);
  const ws = state.settings.weekStartsOn;

  // Overall tiles
  const totalDone = Object.values(state.entries).reduce((acc, day) =>
    acc + habits.filter(h => isDone(h, day[h.id])).length, 0);
  const avg30 = Math.round(habits.reduce((a, h) => a + completionRate(state, h, 30, ws), 0) / habits.length);
  const bestStreakAll = habits.reduce((best, h) => {
    const s = bestStreak(state, h, ws);
    return s.value > best.value ? { ...s, name: h.name } : best;
  }, { value: 0, unit: 'day', name: '—' });

  const grid = document.createElement('div');
  grid.className = 'stat-grid';
  grid.innerHTML = `
    <div class="card stat-box"><div class="stat-value">${totalDone}</div><div class="stat-label">Total check-ins</div></div>
    <div class="card stat-box"><div class="stat-value">${avg30}%</div><div class="stat-label">30-day consistency</div></div>
    <div class="card stat-box"><div class="stat-value">${bestStreakAll.value}</div><div class="stat-label">Best streak (${esc(bestStreakAll.name)})</div></div>
    <div class="card stat-box"><div class="stat-value">${habits.length}</div><div class="stat-label">Active habits</div></div>`;
  root.appendChild(grid);

  // Achievements
  const achTitle = document.createElement('div');
  achTitle.className = 'section-title';
  achTitle.style.marginTop = '4px';
  achTitle.textContent = `Achievements (${Object.keys(state.unlocked || {}).length}/${ACHIEVEMENTS.length})`;
  root.appendChild(achTitle);
  const achGrid = document.createElement('div');
  achGrid.className = 'ach-grid';
  for (const a of ACHIEVEMENTS) {
    const when = (state.unlocked || {})[a.id];
    const el = document.createElement('div');
    el.className = 'card ach' + (when ? '' : ' locked');
    el.innerHTML = `
      <div class="ach-emoji">${a.emoji}</div>
      <div class="ach-name">${esc(a.name)}</div>
      <div class="ach-desc muted">${when ? 'Earned ' + esc(when) : esc(a.desc)}</div>`;
    el.title = a.desc;
    achGrid.appendChild(el);
  }
  root.appendChild(achGrid);

  // Weekday breakdown
  const wdCard = document.createElement('div');
  wdCard.className = 'card habit-stats-card';
  wdCard.innerHTML = '<div class="habit-stats-head"><span class="habit-name">📅 Check-ins by weekday</span></div>';
  wdCard.appendChild(renderWeekdayBars(weekdayBreakdown(state, habits)));
  root.appendChild(wdCard);

  // Per-habit cards
  for (const habit of habits) {
    const cur = currentStreak(state, habit, ws);
    const best = bestStreak(state, habit, ws);
    const card = document.createElement('div');
    card.className = 'card habit-stats-card';

    const head = document.createElement('div');
    head.className = 'habit-stats-head';
    head.innerHTML = `
      <span style="font-size:20px">${habit.emoji}</span>
      <span class="habit-name">${esc(habit.name)}</span>
      <span class="badges">
        <span class="badge ${cur.value > 0 ? 'hot' : ''}">🔥 ${cur.value} ${cur.unit}${cur.value !== 1 ? 's' : ''}</span>
        <span class="badge">🏆 best ${best.value}</span>
        <span class="badge">7d ${completionRate(state, habit, 7, ws)}%</span>
        <span class="badge">30d ${completionRate(state, habit, 30, ws)}%</span>
        <span class="badge">90d ${completionRate(state, habit, 90, ws)}%</span>
      </span>`;
    const shareBtn = document.createElement('button');
    shareBtn.className = 'btn sm';
    shareBtn.textContent = '📤 Share';
    shareBtn.title = 'Share your streak as an image';
    shareBtn.addEventListener('click', () => shareHabitCard(habit));
    head.appendChild(shareBtn);
    card.appendChild(head);

    const wrap = document.createElement('div');
    wrap.className = 'heatmap-wrap';
    wrap.appendChild(renderHeatmap(state, habit, ws));
    card.appendChild(wrap);
    root.appendChild(card);
    // Scroll heatmap to the most recent weeks
    requestAnimationFrame(() => { wrap.scrollLeft = wrap.scrollWidth; });
  }
}

// ---------------- Manage (Habits) ----------------

let presetCategoryFilter = null;

function renderManage(root) {
  const head = document.createElement('div');
  head.className = 'spread';
  head.innerHTML = '<div class="section-title" style="margin:0">Your habits</div>';
  const addBtn = document.createElement('button');
  addBtn.className = 'btn primary';
  addBtn.textContent = '+ New habit';
  addBtn.addEventListener('click', () => openHabitEditor(null));
  head.appendChild(addBtn);
  root.appendChild(head);

  const list = document.createElement('div');
  list.className = 'habit-list';
  list.style.marginTop = '12px';

  if (!state.habits.length) {
    list.innerHTML = '<p class="muted small">Nothing yet — pick from the library below or create your own.</p>';
  }

  for (const habit of state.habits) {
    const row = document.createElement('div');
    row.className = 'card manage-habit' + (habit.archived ? ' archived' : '');
    row.innerHTML = `
      <span style="font-size:20px">${habit.emoji}</span>
      <span class="habit-name">${esc(habit.name)}</span>
      <span class="freq-label">${esc(freqLabel(habit))}</span>`;

    const editBtn = document.createElement('button');
    editBtn.className = 'btn sm';
    editBtn.textContent = 'Edit';
    editBtn.addEventListener('click', () => openHabitEditor(habit));

    const archBtn = document.createElement('button');
    archBtn.className = 'btn sm';
    archBtn.textContent = habit.archived ? 'Unarchive' : 'Archive';
    archBtn.addEventListener('click', () => {
      habit.archived = !habit.archived;
      persist();
      toast(habit.archived ? 'Archived (history kept)' : 'Back in rotation');
    });

    row.appendChild(editBtn);
    row.appendChild(archBtn);
    list.appendChild(row);
  }
  root.appendChild(list);

  // Preset library
  const libTitle = document.createElement('div');
  libTitle.className = 'section-title';
  libTitle.textContent = 'Habit library';
  root.appendChild(libTitle);

  const pills = document.createElement('div');
  pills.className = 'category-pills';
  const cats = Object.keys(PRESETS);
  const allPill = document.createElement('button');
  allPill.className = 'pill' + (presetCategoryFilter === null ? ' active' : '');
  allPill.textContent = 'All';
  allPill.addEventListener('click', () => { presetCategoryFilter = null; renderView(); });
  pills.appendChild(allPill);
  for (const cat of cats) {
    const pill = document.createElement('button');
    pill.className = 'pill' + (presetCategoryFilter === cat ? ' active' : '');
    pill.textContent = cat;
    pill.addEventListener('click', () => { presetCategoryFilter = cat; renderView(); });
    pills.appendChild(pill);
  }
  root.appendChild(pills);

  const grid = document.createElement('div');
  grid.className = 'preset-grid';
  const existingNames = new Set(state.habits.map(h => h.name.toLowerCase()));
  const shown = presetCategoryFilter ? { [presetCategoryFilter]: PRESETS[presetCategoryFilter] } : PRESETS;

  let colorIdx = state.habits.length;
  for (const [cat, items] of Object.entries(shown)) {
    for (const preset of items) {
      const added = existingNames.has(preset.name.toLowerCase());
      const card = document.createElement('div');
      card.className = 'card preset-card';
      card.innerHTML = `
        <span style="font-size:20px">${preset.emoji}</span>
        <span class="preset-name">${esc(preset.name)}<br><span class="muted small">${esc(cat)}</span></span>
        ${added ? '<span class="added-mark">Added ✓</span>' : '<span class="muted">+</span>'}`;
      if (!added) {
        card.addEventListener('click', () => {
          state.habits.push({
            id: crypto.randomUUID(),
            name: preset.name,
            emoji: preset.emoji,
            color: PRESET_COLORS[colorIdx++ % PRESET_COLORS.length],
            category: cat,
            frequency: preset.frequency || { type: 'daily' },
            goal: preset.goal || { type: 'check' },
            createdAt: new Date().toISOString(),
            archived: false,
          });
          persist();
          toast(`${preset.emoji} ${preset.name} added`);
        });
      }
      grid.appendChild(card);
    }
  }
  root.appendChild(grid);
}

// ---------------- Habit editor modal ----------------

function openHabitEditor(habit) {
  const isNew = !habit;
  const draft = habit ? JSON.parse(JSON.stringify(habit)) : {
    id: crypto.randomUUID(),
    name: '', emoji: '✅', color: PRESET_COLORS[state.habits.length % PRESET_COLORS.length],
    category: 'Custom',
    frequency: { type: 'daily' },
    goal: { type: 'check' },
    createdAt: new Date().toISOString(),
    archived: false,
  };

  const modal = openModal();
  modal.innerHTML = `<h2>${isNew ? 'New habit' : 'Edit habit'}</h2>`;

  const nameField = document.createElement('label');
  nameField.className = 'field';
  nameField.innerHTML = '<span>Name</span>';
  const nameInput = document.createElement('input');
  nameInput.value = draft.name;
  nameInput.placeholder = 'e.g. Morning walk';
  nameInput.addEventListener('input', () => { draft.name = nameInput.value; });
  nameField.appendChild(nameInput);
  modal.appendChild(nameField);

  // Emoji picker
  const emojiField = document.createElement('label');
  emojiField.className = 'field';
  emojiField.innerHTML = '<span>Icon</span>';
  const emojiRow = document.createElement('div');
  emojiRow.className = 'emoji-row';
  for (const em of EMOJI_CHOICES) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'emoji-opt' + (draft.emoji === em ? ' active' : '');
    b.textContent = em;
    b.addEventListener('click', () => {
      draft.emoji = em;
      emojiRow.querySelectorAll('.emoji-opt').forEach(x => x.classList.toggle('active', x.textContent === em));
    });
    emojiRow.appendChild(b);
  }
  emojiField.appendChild(emojiRow);
  modal.appendChild(emojiField);

  // Color picker
  const colorField = document.createElement('label');
  colorField.className = 'field';
  colorField.innerHTML = '<span>Color</span>';
  const colorRow = document.createElement('div');
  colorRow.className = 'color-row';
  for (const c of PRESET_COLORS) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'color-opt' + (draft.color === c ? ' active' : '');
    b.style.background = c;
    b.addEventListener('click', () => {
      draft.color = c;
      colorRow.querySelectorAll('.color-opt').forEach(x => x.classList.toggle('active', x === b));
    });
    colorRow.appendChild(b);
  }
  colorField.appendChild(colorRow);
  modal.appendChild(colorField);

  // Frequency
  const freqField = document.createElement('label');
  freqField.className = 'field';
  freqField.innerHTML = '<span>Frequency</span>';
  const freqSel = document.createElement('select');
  freqSel.innerHTML = `
    <option value="daily">Every day</option>
    <option value="weekdays">Specific days of the week</option>
    <option value="timesPerWeek">N times per week</option>`;
  freqSel.value = draft.frequency.type;
  freqField.appendChild(freqSel);
  modal.appendChild(freqField);

  const freqDetail = document.createElement('div');
  modal.appendChild(freqDetail);

  function renderFreqDetail() {
    freqDetail.innerHTML = '';
    if (draft.frequency.type === 'weekdays') {
      const names = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];
      const row = document.createElement('div');
      row.className = 'weekday-row';
      row.style.marginBottom = '14px';
      if (!draft.frequency.days) draft.frequency.days = [1, 2, 3, 4, 5];
      names.forEach((n, i) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'weekday-opt' + (draft.frequency.days.includes(i) ? ' active' : '');
        b.textContent = n;
        b.addEventListener('click', () => {
          const days = draft.frequency.days;
          const idx = days.indexOf(i);
          if (idx >= 0) { if (days.length > 1) days.splice(idx, 1); }
          else days.push(i);
          b.classList.toggle('active', days.includes(i));
        });
        row.appendChild(b);
      });
      freqDetail.appendChild(row);
    } else if (draft.frequency.type === 'timesPerWeek') {
      const lab = document.createElement('label');
      lab.className = 'field';
      lab.innerHTML = '<span>Times per week</span>';
      const inp = document.createElement('input');
      inp.type = 'number'; inp.min = 1; inp.max = 7;
      inp.value = draft.frequency.count || 3;
      inp.addEventListener('input', () => { draft.frequency.count = Math.max(1, Math.min(7, Number(inp.value) || 1)); });
      lab.appendChild(inp);
      freqDetail.appendChild(lab);
    }
  }

  freqSel.addEventListener('change', () => {
    const t = freqSel.value;
    draft.frequency = t === 'weekdays' ? { type: 'weekdays', days: [1, 2, 3, 4, 5] }
      : t === 'timesPerWeek' ? { type: 'timesPerWeek', count: 3 }
      : { type: 'daily' };
    renderFreqDetail();
  });
  renderFreqDetail();

  // Goal
  const goalField = document.createElement('label');
  goalField.className = 'field';
  goalField.innerHTML = '<span>Goal type</span>';
  const goalSel = document.createElement('select');
  goalSel.innerHTML = `
    <option value="check">Simple check-off</option>
    <option value="quantity">Quantity (e.g. 8 glasses, 20 pages)</option>`;
  goalSel.value = draft.goal.type;
  goalField.appendChild(goalSel);
  modal.appendChild(goalField);

  const goalDetail = document.createElement('div');
  modal.appendChild(goalDetail);

  function renderGoalDetail() {
    goalDetail.innerHTML = '';
    if (draft.goal.type !== 'quantity') return;
    const row = document.createElement('div');
    row.className = 'row';
    row.style.marginBottom = '14px';
    const target = document.createElement('input');
    target.type = 'number'; target.min = 1;
    target.value = draft.goal.target || 1;
    target.placeholder = 'Target';
    target.addEventListener('input', () => { draft.goal.target = Math.max(1, Number(target.value) || 1); });
    const unit = document.createElement('input');
    unit.value = draft.goal.unit || '';
    unit.placeholder = 'Unit (glasses, pages…)';
    unit.addEventListener('input', () => { draft.goal.unit = unit.value; });
    row.appendChild(target);
    row.appendChild(unit);
    goalDetail.appendChild(row);
  }

  goalSel.addEventListener('change', () => {
    draft.goal = goalSel.value === 'quantity' ? { type: 'quantity', target: 1, unit: '' } : { type: 'check' };
    renderGoalDetail();
  });
  renderGoalDetail();

  // Reminder
  const remField = document.createElement('label');
  remField.className = 'field';
  remField.innerHTML = '<span>Reminder (optional — notifies while the app is open)</span>';
  const remRow = document.createElement('div');
  remRow.className = 'row';
  const remInput = document.createElement('input');
  remInput.type = 'time';
  remInput.value = draft.reminder || '';
  remInput.addEventListener('input', () => { draft.reminder = remInput.value || undefined; });
  const remClear = document.createElement('button');
  remClear.type = 'button';
  remClear.className = 'btn sm';
  remClear.textContent = 'Clear';
  remClear.addEventListener('click', () => { remInput.value = ''; draft.reminder = undefined; });
  remRow.appendChild(remInput);
  remRow.appendChild(remClear);
  remField.appendChild(remRow);
  modal.appendChild(remField);

  // Actions
  const actions = document.createElement('div');
  actions.className = 'modal-actions';

  if (!isNew) {
    const delBtn = document.createElement('button');
    delBtn.className = 'btn danger';
    delBtn.textContent = 'Delete';
    delBtn.style.marginRight = 'auto';
    delBtn.addEventListener('click', () => {
      if (!confirm(`Delete "${habit.name}" and all its history? Archiving keeps the history.`)) return;
      state.habits = state.habits.filter(h => h.id !== habit.id);
      for (const day of Object.values(state.entries)) delete day[habit.id];
      persist();
      closeModal();
      toast('Habit deleted');
    });
    actions.appendChild(delBtn);
  }

  const cancelBtn = document.createElement('button');
  cancelBtn.className = 'btn';
  cancelBtn.textContent = 'Cancel';
  cancelBtn.addEventListener('click', closeModal);

  const saveBtn = document.createElement('button');
  saveBtn.className = 'btn primary';
  saveBtn.textContent = isNew ? 'Add habit' : 'Save';
  saveBtn.addEventListener('click', () => {
    if (!draft.name.trim()) { toast('Give it a name first'); nameInput.focus(); return; }
    draft.name = draft.name.trim();
    if (isNew) state.habits.push(draft);
    else Object.assign(habit, draft);
    persist();
    closeModal();
    toast(isNew ? `${draft.emoji} ${draft.name} added` : 'Saved');
  });

  actions.appendChild(cancelBtn);
  actions.appendChild(saveBtn);
  modal.appendChild(actions);
  nameInput.focus();
}

// ---------------- Settings ----------------

const THEMES = [
  { id: 'midnight', name: 'Midnight', dots: ['#0f1220', '#7c8cff', '#4ade80'] },
  { id: 'daylight', name: 'Daylight', dots: ['#f5f6fa', '#4f63ff', '#16a34a'] },
  { id: 'ocean', name: 'Ocean', dots: ['#06222e', '#2dd4bf', '#34d399'] },
  { id: 'forest', name: 'Forest', dots: ['#101c12', '#84cc16', '#4ade80'] },
  { id: 'sunset', name: 'Sunset', dots: ['#221019', '#fb923c', '#f43f5e'] },
  { id: 'rose', name: 'Rosé', dots: ['#fdf2f6', '#ec4899', '#10b981'] },
  { id: 'mono', name: 'Mono', dots: ['#fafafa', '#171717', '#737373'] },
  { id: 'terminal', name: 'Terminal', dots: ['#000000', '#33ff66', '#1d9941'] },
];

function renderSettings(root) {
  // Personalize
  const pTitle = document.createElement('div');
  pTitle.className = 'section-title';
  pTitle.style.marginTop = '0';
  pTitle.textContent = 'Personalize';
  root.appendChild(pTitle);

  const pCard = document.createElement('div');
  pCard.className = 'card';

  const nameField = document.createElement('label');
  nameField.className = 'field';
  nameField.innerHTML = '<span>Your name (for the greeting)</span>';
  const nameInput = document.createElement('input');
  nameInput.placeholder = 'e.g. Shyamu';
  nameInput.value = state.settings.userName || '';
  nameInput.addEventListener('change', () => {
    state.settings.userName = nameInput.value.trim();
    persist(false);
    toast('👋 Saved');
  });
  nameField.appendChild(nameInput);
  pCard.appendChild(nameField);

  const photoField = document.createElement('div');
  photoField.className = 'field';
  photoField.innerHTML = '<span style="display:block;font-size:13px;font-weight:600;color:var(--text-dim);margin-bottom:6px">Background photo</span>';
  const photoRow = document.createElement('div');
  photoRow.className = 'row wrap';
  if (state.settings.backgroundImage) {
    const thumb = document.createElement('img');
    thumb.className = 'bg-thumb';
    thumb.src = state.settings.backgroundImage;
    thumb.alt = 'Current background';
    photoRow.appendChild(thumb);
  }
  const photoInput = document.createElement('input');
  photoInput.type = 'file';
  photoInput.accept = 'image/*';
  photoInput.hidden = true;
  photoInput.addEventListener('change', async () => {
    const file = photoInput.files[0];
    if (!file) return;
    try {
      state.settings.backgroundImage = await resizeImageToDataURL(file);
      applyBackground();
      persist(false);
      renderView();
      toast('🖼️ Background set');
    } catch (e) {
      toast('⚠️ ' + e.message);
    } finally {
      photoInput.value = '';
    }
  });
  const photoBtn = document.createElement('button');
  photoBtn.className = 'btn';
  photoBtn.textContent = state.settings.backgroundImage ? 'Change photo' : '🖼️ Add your photo';
  photoBtn.addEventListener('click', () => photoInput.click());
  photoRow.appendChild(photoBtn);
  if (state.settings.backgroundImage) {
    const rmBtn = document.createElement('button');
    rmBtn.className = 'btn';
    rmBtn.textContent = 'Remove';
    rmBtn.addEventListener('click', () => {
      delete state.settings.backgroundImage;
      applyBackground();
      persist(false);
      renderView();
      toast('Background removed');
    });
    photoRow.appendChild(rmBtn);
  }
  photoRow.appendChild(photoInput);
  photoField.appendChild(photoRow);
  const photoHint = document.createElement('p');
  photoHint.className = 'muted small';
  photoHint.style.marginTop = '8px';
  photoHint.textContent = 'Any photo from your gallery becomes the app backdrop, softly dimmed so everything stays readable.';
  photoField.appendChild(photoHint);
  pCard.appendChild(photoField);

  const quoteRow = document.createElement('div');
  quoteRow.className = 'row';
  const quoteBtn = document.createElement('button');
  quoteBtn.className = 'btn' + (state.settings.showQuote !== false ? ' primary' : '');
  quoteBtn.textContent = state.settings.showQuote !== false ? '💬 Daily quote: on' : '💬 Daily quote: off';
  quoteBtn.addEventListener('click', () => {
    state.settings.showQuote = state.settings.showQuote === false;
    persist(false);
    renderView();
  });
  quoteRow.appendChild(quoteBtn);
  pCard.appendChild(quoteRow);
  root.appendChild(pCard);

  // Themes
  const themeTitle = document.createElement('div');
  themeTitle.className = 'section-title';
  themeTitle.textContent = 'Theme';
  root.appendChild(themeTitle);

  const grid = document.createElement('div');
  grid.className = 'theme-grid';
  for (const t of THEMES) {
    const sw = document.createElement('div');
    sw.className = 'theme-swatch' + (state.settings.theme === t.id ? ' active' : '');
    sw.innerHTML = `
      <div class="swatch-dots">${t.dots.map(c => `<span class="dot" style="background:${c};border:1px solid var(--border)"></span>`).join('')}</div>
      <div class="swatch-name">${t.name}</div>`;
    sw.addEventListener('click', () => {
      state.settings.theme = t.id;
      applyTheme();
      persist(false);
      renderView();
    });
    grid.appendChild(sw);
  }
  root.appendChild(grid);

  // Week start
  const wsTitle = document.createElement('div');
  wsTitle.className = 'section-title';
  wsTitle.textContent = 'Week starts on';
  root.appendChild(wsTitle);
  const wsCard = document.createElement('div');
  wsCard.className = 'card row';
  for (const [val, label] of [[1, 'Monday'], [0, 'Sunday']]) {
    const b = document.createElement('button');
    b.className = 'btn' + (state.settings.weekStartsOn === val ? ' primary' : '');
    b.textContent = label;
    b.addEventListener('click', () => {
      state.settings.weekStartsOn = val;
      persist(false);
      renderView();
    });
    wsCard.appendChild(b);
  }
  root.appendChild(wsCard);

  // Data location
  const dataTitle = document.createElement('div');
  dataTitle.className = 'section-title';
  dataTitle.textContent = API.mode === 'server' ? 'Data file (Google Drive sync)' : 'Data storage';
  root.appendChild(dataTitle);

  if (API.mode === 'local') {
    const localCard = document.createElement('div');
    localCard.className = 'card';
    localCard.innerHTML = `
      <p class="small">📱 Data is stored <b>on this device</b> — it stays available offline and never leaves your phone.</p>
      <p class="muted small" style="margin-top:8px">To back up or move data between devices, use Export / Import below (e.g. save the export to Google Drive).</p>`;
    root.appendChild(localCard);
    renderRemindersSection(root);
    renderGetAppSection(root);
    renderBackupSection(root);
    renderShortcutsSection(root);
    return;
  }

  const dataCard = document.createElement('div');
  dataCard.className = 'card';
  dataCard.innerHTML = `
    <p class="small" style="margin-bottom:10px">Current location:<br><code style="word-break:break-all">${esc(currentDataPath || 'default')}</code></p>
    <p class="muted small" style="margin-bottom:12px">
      To sync with Google Drive, install <b>Google Drive for Desktop</b> and point the data file inside your Drive folder, e.g.<br>
      <code>~/Library/CloudStorage/GoogleDrive-you@gmail.com/My Drive/habits.json</code>
    </p>`;
  const pathRow = document.createElement('div');
  pathRow.className = 'row';
  const pathInput = document.createElement('input');
  pathInput.placeholder = '~/path/to/habits.json';
  const moveBtn = document.createElement('button');
  moveBtn.className = 'btn primary';
  moveBtn.textContent = 'Move';
  moveBtn.addEventListener('click', async () => {
    const p = pathInput.value.trim();
    if (!p) return toast('Enter a path first');
    try {
      currentDataPath = await API.setDataPath(p);
      toast('✅ Data file moved — Drive will sync it');
      renderView();
    } catch (e) {
      toast('⚠️ ' + e.message);
    }
  });
  pathRow.appendChild(pathInput);
  pathRow.appendChild(moveBtn);
  dataCard.appendChild(pathRow);
  root.appendChild(dataCard);

  renderRemindersSection(root);
  renderGetAppSection(root);
  renderBackupSection(root);
  renderShortcutsSection(root);
}

function renderRemindersSection(root) {
  const title = document.createElement('div');
  title.className = 'section-title';
  title.textContent = 'Reminders';
  root.appendChild(title);

  const card = document.createElement('div');
  card.className = 'card';
  card.innerHTML = '<p class="small" style="margin-bottom:10px">Give any habit a reminder time when editing it (Habits tab → Edit). Reminders fire while the app is open.</p>';
  const btn = document.createElement('button');
  btn.className = 'btn';
  const granted = 'Notification' in window && Notification.permission === 'granted';
  btn.textContent = granted ? '🔔 Notifications enabled' : '🔔 Enable notifications';
  btn.disabled = granted;
  btn.addEventListener('click', async () => {
    if (await enableNotifications()) renderView();
  });
  card.appendChild(btn);
  root.appendChild(card);
}

function renderGetAppSection(root) {
  const title = document.createElement('div');
  title.className = 'section-title';
  title.textContent = 'Get the app';
  root.appendChild(title);

  const card = document.createElement('div');
  card.className = 'card spread';
  card.innerHTML = '<p class="small">📲 Put Habits on your phone — Android app or installable web app.</p>';
  const link = document.createElement('a');
  link.className = 'btn primary';
  link.style.textDecoration = 'none';
  link.href = '/get.html';
  link.textContent = 'Download';
  card.appendChild(link);
  root.appendChild(card);
}

function renderBackupSection(root) {
  // Backup
  const backupTitle = document.createElement('div');
  backupTitle.className = 'section-title';
  backupTitle.textContent = 'Backup';
  root.appendChild(backupTitle);

  const backupCard = document.createElement('div');
  backupCard.className = 'card row wrap';

  const exportBtn = document.createElement('button');
  exportBtn.className = 'btn';
  exportBtn.textContent = '⬇ Export JSON';
  exportBtn.addEventListener('click', () => {
    const blob = new Blob([JSON.stringify(state, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `habits-export-${todayKey()}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  });

  const importBtn = document.createElement('button');
  importBtn.className = 'btn';
  importBtn.textContent = '⬆ Import JSON';
  const fileInput = document.createElement('input');
  fileInput.type = 'file';
  fileInput.accept = '.json';
  fileInput.hidden = true;
  fileInput.addEventListener('change', async () => {
    const file = fileInput.files[0];
    if (!file) return;
    try {
      const imported = JSON.parse(await file.text());
      if (!Array.isArray(imported.habits) || typeof imported.entries !== 'object') throw new Error('not a habit tracker export');
      if (!confirm(`Replace current data with "${file.name}"? (${imported.habits.length} habits)`)) return;
      state = imported;
      if (!state.settings) state.settings = { theme: 'midnight', weekStartsOn: 1 };
      applyTheme();
      await API.saveNow(state);
      renderView();
      toast('✅ Imported');
    } catch (e) {
      toast('⚠️ Import failed: ' + e.message);
    } finally {
      fileInput.value = '';
    }
  });
  importBtn.addEventListener('click', () => fileInput.click());

  backupCard.appendChild(exportBtn);
  backupCard.appendChild(importBtn);
  backupCard.appendChild(fileInput);
  root.appendChild(backupCard);
  if (API.mode === 'server') {
    const note = document.createElement('p');
    note.className = 'muted small';
    note.style.marginTop = '8px';
    note.textContent = 'The server also keeps the last 5 daily backups in data/backups/.';
    root.appendChild(note);
  }
}

function renderShortcutsSection(root) {
  const scTitle = document.createElement('div');
  scTitle.className = 'section-title';
  scTitle.textContent = 'Keyboard shortcuts';
  root.appendChild(scTitle);
  const scCard = document.createElement('div');
  scCard.className = 'card small muted';
  scCard.innerHTML = '<b>1–9</b> toggle today\'s habits &nbsp;·&nbsp; <b>t</b> Today &nbsp;·&nbsp; <b>w</b> Week &nbsp;·&nbsp; <b>s</b> Stats &nbsp;·&nbsp; <b>m</b> Habits &nbsp;·&nbsp; <b>g</b> Settings';
  root.appendChild(scCard);
}
