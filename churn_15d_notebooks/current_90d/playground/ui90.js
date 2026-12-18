const LABELS = {platform: 'Platform', city: 'City', basket: 'Basket', items: 'Items in first order', discount: 'Discount', join_date: 'Joining date', rent: 'Monthly rent'};
const showTab = (id) => {
  document.querySelectorAll('.cp-section').forEach((s) => { s.hidden = s.id !== id; });
  document.querySelectorAll('.cp-tab').forEach((b) => { b.setAttribute('aria-selected', String(b.getAttribute('aria-controls') === id)); });
  dash.setLink(id);
};
const bindControls = () => {
  const p = dash.params();
  const bind = (id, key, def, num, extra) => document.querySelectorAll(`#${id}`).forEach((s) => {
    if (document.activeElement !== s) s.value = String(p[key] ?? def);
    s.onchange = () => dash.setParams({[key]: num ? Number(s.value) : s.value, ...(extra || {})});
  });
  bind('cp-share', 'share', 2, true); bind('cp-fdim', 'fdim', '', false, {fval: ''}); bind('cp-cmp', 'cmp', 'platform', false); bind('cp-view', 'view', 'missed', false);
  document.querySelectorAll('#cp-clear').forEach((b) => { b.onclick = () => dash.setParams({fdim: '', fval: ''}); b.disabled = !p.fdim; });
  document.querySelectorAll('.cp-tab').forEach((b) => { b.onclick = () => showTab(b.getAttribute('aria-controls')); });
  ['cp-c0', 'cp-c1', 'cp-c2'].forEach((c, i) => document.querySelectorAll(`.${c}`).forEach((e) => { e.style.background = dash.colors[i]; }));
};
dash.onData(bindControls);
if (location.hash === '#team') showTab('team');
let printOpen = null;
window.addEventListener('beforeprint', () => { if (printOpen === null) { printOpen = [...document.querySelectorAll('.cp-section')].filter((s) => !s.hidden).map((s) => s.id); document.querySelectorAll('.cp-section').forEach((s) => { s.hidden = false; }); } });
window.addEventListener('afterprint', () => { if (printOpen) { document.querySelectorAll('.cp-section').forEach((s) => { s.hidden = !printOpen.includes(s.id); }); printOpen = null; } });

const fmt = d3.format(','), P = (v) => `${d3.format('.1f')(v).replace(/\.0$/, '')}%`;
const num = (v, field) => (v == null ? '—' : field.endsWith('_pct') ? d3.format('.1f')(v).replace(/\.0$/, '') : fmt(v));
const field = (name, src, f) => dash.draw(name, (el) => {
  const k = dash.data(src); el.classList.remove('dash-skeleton');
  el.textContent = k.status === 'ok' && k.data && k.data.length ? num(k.data[0][f], f) : '—';
});
for (const [n, f] of Object.entries({'k-leavers': 'leavers', 'k-caught': 'caught', 'k-recall': 'recall_pct', 'k-share': 'share_pct', 'k-precision': 'precision_pct',
  't-leavers': 'leavers', 't-caught': 'caught', 't-missed': 'missed', 't-false': 'false_alarms', 't-precision': 'precision_pct', 't-recall': 'recall_pct'})) field(n, 'kpi', f);
for (const [n, f] of Object.entries({'s-onein': 'one_in', 's-joiners': 'joiners', 's-leavers': 'leavers', 's-median': 'median_day'})) field(n, 'timing', f);
const pick = (name, src, key, val) => dash.draw(name, (el) => {
  const s = dash.data(src); el.classList.remove('dash-skeleton');
  const r = s.status === 'ok' && s.data ? s.data.find((x) => x[key] === val) : null; el.textContent = r ? fmt(r.customers) : '—';
});
pick('s-nowarn', 'leaver_outcome', 'status', 'Missed: no warning in the app');
pick('s-close', 'missed_closeness', 'gap', 'Up to 2 times the list');
pick('s-later', 'flagged_funnel', 'step', 'Left at any time');

dash.draw('fval', (sel) => {
  const p = dash.params(), c = dash.data('customers');
  if (!p.fdim) { sel.replaceChildren(new Option('Pick a field first', '')); sel.disabled = true; return; }
  sel.disabled = false;
  const counts = new Map(); if (c.status === 'ok') for (const r of c.data) { const v = r[p.fdim] ?? 'Unknown'; counts.set(v, (counts.get(v) || 0) + 1); }
  const vals = [...counts.entries()].sort((a, b) => b[1] - a[1]);
  sel.replaceChildren(new Option(`All (${LABELS[p.fdim]})`, ''), ...vals.map(([v, n]) => new Option(`${v} (${fmt(n)})`, v)));
  sel.value = p.fval ?? '';
  sel.onchange = () => dash.setParams({fval: sel.value});
});
dash.draw('focus-chip', (el) => {
  const p = dash.params(), k = dash.data('kpi'); el.classList.remove('dash-skeleton');
  if (!p.fdim || !p.fval) { el.textContent = 'Showing all July joiners'; return; }
  el.textContent = `Showing ${LABELS[p.fdim]}: ${p.fval}` + (k.status === 'ok' && k.data && k.data.length ? ` (${fmt(k.data[0].joiners)} customers)` : '');
});

const tipBox = (el) => d3.select(el).append('div').attr('class', 'cp-tip').attr('hidden', true);
const showTip = (tip, el, ev, title, rows, note) => {
  tip.attr('hidden', null).selectAll('*').remove(); tip.append('div').attr('class', 'cp-tt').text(title);
  rows.forEach(([k, v]) => { const r = tip.append('div').attr('class', 'cp-tr'); r.append('span').text(k); r.append('b').text(v); });
  if (note) tip.append('div').attr('class', 'cp-tn').text(note);
  const [mx, my] = d3.pointer(ev, el), w = tip.node().offsetWidth;
  tip.style('left', `${Math.min(Math.max(0, mx + 12), el.clientWidth - w)}px`).style('top', `${my + 14}px`);
};
const msgIn = (el, t) => { const m = document.createElement('div'); m.className = 'cp-msg'; m.textContent = t; el.append(m); };

// funnel: one tapering band per step, width proportional to the first step, drop-off and reason on the right
window.cpFunnel = (el, src, firstLabel, opts = {}) => {
  const res = dash.data(src); el.replaceChildren();
  if (res.status === 'error') return msgIn(el, 'This funnel could not load its data.');
  if (res.status !== 'ok' || !res.data || !res.data.length) return msgIn(el, '—');
  const rows = res.data, W = Math.max(el.clientWidth, 300), narrow = W < 560, noteW = narrow ? 0 : Math.min(W * 0.36, 280);
  const fw = W - noteW - (narrow ? 0 : 16), stepH = narrow ? 64 : 58, gap = 4, H = rows.length * (stepH + gap);
  const base = opts.base || 0, v0 = rows[base].customers || 1, minW = fw * 0.12, cx = fw / 2;
  const wOf = (v, i) => (i < base ? fw : Math.max(minW, fw * (base ? 0.8 : 1) * v / v0));
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img')
    .attr('aria-label', `${el.closest('section, article')?.querySelector('h2')?.textContent ?? 'Funnel'}: ${rows.map((r) => `${r.step} ${r.customers}`).join(', ')}`);
  const tip = tipBox(el);
  const wrap = (text, width) => { const words = String(text).split(' '); const lines = []; let line = '';
    const t = svg.append('text'); for (const w of words) { t.text(line ? `${line} ${w}` : w); if (t.node().getComputedTextLength() > width && line) { lines.push(line); line = w; } else line = line ? `${line} ${w}` : w; }
    if (line) lines.push(line); t.remove(); return lines; };
  rows.forEach((d, i) => {
    const y = i * (stepH + gap), wt = wOf(d.customers, i), wb = i < rows.length - 1 ? wOf(rows[i + 1].customers, i + 1) : wt * 0.92;
    const g = svg.append('g');
    g.append('path').attr('d', `M${cx - wt / 2},${y} L${cx + wt / 2},${y} L${cx + wb / 2},${y + stepH} L${cx - wb / 2},${y + stepH} Z`)
      .style('fill', dash.colors[i === rows.length - 1 ? 0 : 0]).style('fill-opacity', String(0.12 + 0.5 * (i / Math.max(1, rows.length - 1))))
      .style('stroke', dash.colors[0]).style('stroke-width', '1');
    g.append('text').attr('class', 'cp-fv').attr('x', cx).attr('y', y + stepH / 2 - 6).attr('text-anchor', 'middle')
      .text(i === 0 ? fmt(d.customers) : d.pct_label != null ? `${fmt(d.customers)}  ·  ${P(d.pct_label)} ${d.pct_of}` : `${fmt(d.customers)}  ·  ${P(d.pct_of_first)} of ${firstLabel}`);
    g.append('text').attr('class', 'cp-fl').attr('x', cx).attr('y', y + stepH / 2 + 12).attr('text-anchor', 'middle').text(d.step);
    if (i > 0 && d.dropped > 0) {
      if (!narrow) {
        const lines = [`−${fmt(d.dropped)} ${d.why_dropped}`];
        const ls = wrap(lines[0], noteW - 8), ny = y - gap / 2 - (ls.length - 1) * 7;
        const t = g.append('text').attr('class', 'cp-fd').attr('x', fw + 16).attr('y', ny).attr('dy', '0.35em');
        ls.forEach((l, j) => t.append('tspan').attr('x', fw + 16).attr('dy', j ? '1.2em' : '0.35em').text(l));
        g.append('line').attr('x1', cx + Math.max(wt, wOf(rows[i - 1].customers, i - 1)) / 2 + 4).attr('x2', fw + 10).attr('y1', y - gap / 2).attr('y2', y - gap / 2)
          .style('stroke', 'var(--cds-chart-reference)').style('stroke-dasharray', '3 3');
      }
    }
    g.append('rect').attr('x', 0).attr('y', y).attr('width', W).attr('height', stepH).style('fill', 'transparent')
      .on('mousemove', (ev) => showTip(tip, el, ev, d.step, [['Customers', fmt(d.customers)], ...(d.pct_label != null ? [[`Share ${d.pct_of}`, P(d.pct_label)]] : []), [`Share of ${firstLabel}`, P(d.pct_of_first)], ['Share of the step before', P(d.pct_of_previous)], ['Dropped at this step', fmt(d.dropped)]],
        i > 0 && d.dropped ? `Dropped: ${d.why_dropped}.` : ''))
      .on('mouseleave', () => tip.attr('hidden', true));
  });
  if (narrow) {
    const notes = d3.select(el).append('div').attr('class', 'cp-sub');
    rows.slice(1).filter((d) => d.dropped > 0).forEach((d) => notes.append('div').text(`−${fmt(d.dropped)} at "${d.step}": ${d.why_dropped}`));
  }
};

window.cpHBars = (el, src, cat, parts, right, tipRows, note) => {
  const res = dash.data(src); el.replaceChildren();
  if (res.status === 'error') return msgIn(el, 'This chart could not load its data.');
  if (res.status !== 'ok' || !res.data || !res.data.length) return msgIn(el, '—');
  const rows = res.data, W = Math.max(el.clientWidth, 280), rowH = 28, top = 4, H = top + rows.length * rowH + 4;
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', el.closest('section, article')?.querySelector('h2')?.textContent ?? 'Chart');
  const probe = svg.append('g'), tw = (t, c) => { const x = probe.append('text').attr('class', c || null).text(t); const w = x.node().getComputedTextLength(); x.remove(); return w; };
  const lw = d3.max(rows, (d) => tw(d[cat], 'cp-cat')) || 80, rw = d3.max(rows, (d) => tw(right(d))) || 30; probe.remove();
  const left = Math.min(lw + 10, W * 0.5), x = d3.scaleLinear().domain([0, d3.max(rows, (d) => d3.sum(parts, (p) => d[p.key])) || 1]).range([left, Math.max(left + 20, W - rw - 10)]);
  const tip = tipBox(el);
  const g = svg.selectAll('g.r').data(rows).join('g').attr('class', 'r').attr('transform', (d, i) => `translate(0,${top + i * rowH})`);
  g.append('text').attr('class', 'cp-cat').attr('x', left - 8).attr('y', rowH / 2).attr('dy', '0.35em').attr('text-anchor', 'end').text((d) => d[cat]);
  parts.forEach((p, j) => g.append('rect').attr('y', 5).attr('height', rowH - 10).attr('rx', 2)
    .attr('x', (d) => x(d3.sum(parts.slice(0, j), (q) => d[q.key]))).attr('width', (d) => Math.max(0, x(d[p.key]) - x(0) - (d[p.key] > 0 ? 1 : 0)))
    .each(function (d) { this.style.fill = typeof p.color === 'function' ? p.color(d) : p.color; }));
  g.append('text').attr('x', (d) => x(d3.sum(parts, (p) => d[p.key])) + 6).attr('y', rowH / 2).attr('dy', '0.35em').text(right);
  g.append('rect').attr('x', 0).attr('width', W).attr('height', rowH).style('fill', 'transparent')
    .on('mousemove', (ev, d) => showTip(tip, el, ev, d[cat], tipRows(d), note ? note(d) : ''))
    .on('mouseleave', () => tip.attr('hidden', true));
};

const LC = [{key: 'caught', color: dash.colors[0]}, {key: 'missed', color: dash.colors[1]}];
const leaverTip = (d) => [['Leavers', fmt(d.leavers)], ['Caught', fmt(d.caught)], ['Missed', fmt(d.missed)], ['Recall', P(d.recall_pct)]];
dash.draw('leaver-funnel', (el) => cpFunnel(el, 'leaver_funnel', 'leavers'));
dash.draw('cohort-funnel', (el) => cpFunnel(el, 'cohort_funnel', 'joiners', {base: 1}));
for (const key of ['joined', 'churned', 'caught', 'early30', 'early45']) {
  dash.draw(`g-${key}`, (el) => { const s = dash.data('cohort_funnel'); el.classList.remove('dash-skeleton');
    const r = s.status === 'ok' && s.data ? s.data.find((x) => x.key === key) : null; el.textContent = r ? fmt(r.customers) : '—'; });
  dash.draw(`gp-${key}`, (el) => { const s = dash.data('cohort_funnel'); el.classList.remove('dash-skeleton');
    const r = s.status === 'ok' && s.data ? s.data.find((x) => x.key === key) : null;
    el.textContent = !r ? '—' : r.pct_label == null ? 'new rental customers' : `${P(r.pct_label)} ${r.pct_of}`; });
}
dash.draw('flag-funnel', (el) => cpFunnel(el, 'flagged_funnel', 'flagged'));
dash.draw('leaver-outcome', (el) => cpHBars(el, 'leaver_outcome', 'status', [{key: 'customers', color: (d) => (d.status === 'Caught' ? dash.colors[0] : dash.colors[1])}],
  (d) => `${fmt(d.customers)} (${P(d.share_pct)})`, (d) => [['Leavers', fmt(d.customers)], ['Share of all leavers', P(d.share_pct)]]));
dash.draw('closeness', (el) => cpHBars(el, 'missed_closeness', 'gap', [{key: 'customers', color: dash.colors[1]}],
  (d) => `${fmt(d.customers)} (${P(d.share_pct)})`, (d) => [['Missed leavers', fmt(d.customers)], ['Share of scored missed leavers', P(d.share_pct)]]));
dash.draw('seg-leavers', (el) => cpHBars(el, 'segments', 'segment', LC, (d) => (d.leavers ? `${P(d.recall_pct)} caught` : 'no leavers'),
  (d) => [['Customers', fmt(d.customers)], ['Leavers', fmt(d.leavers)], ['Leave rate', P(d.leave_rate_pct)], ['Caught', fmt(d.caught)], ['Missed', fmt(d.missed)], ['Recall', P(d.recall_pct)]]));
dash.draw('seg-flagged', (el) => cpHBars(el, 'segments', 'segment', [{key: 'caught', color: dash.colors[0]}, {key: 'false_alarms', color: dash.colors[2]}],
  (d) => (d.flagged ? `${P(d.precision_pct)} left` : 'none flagged'),
  (d) => [['Customers', fmt(d.customers)], ['Flagged', fmt(d.flagged)], ['Left by day 90', fmt(d.caught)], ['False alarms', fmt(d.false_alarms)], ['Precision', P(d.precision_pct)]]));
dash.draw('warning', (el) => cpHBars(el, 'by_warning', 'group', LC, (d) => `${P(d.recall_pct)} caught`, leaverTip));
dash.draw('week', (el) => cpHBars(el, 'by_week', 'group', LC, (d) => `${P(d.recall_pct)} caught`, leaverTip));
dash.draw('reason', (el) => cpHBars(el, 'by_reason', 'group', LC, (d) => `${P(d.recall_pct)} caught`, leaverTip));
dash.draw('lead-buckets', (el) => cpHBars(el, 'lead_buckets', 'group', [{key: 'churners', color: (d) => (d.group.startsWith('Caught') ? dash.colors[0] : dash.colors[1])}],
  (d) => `${fmt(d.churners)} (${P(d.share_pct)})`, (d) => [['Churners', fmt(d.churners)], ['Share of all churners', P(d.share_pct)]], (d) => d.example));
dash.draw('notice', (el) => cpHBars(el, 'notice', 'notice', [{key: 'caught', color: dash.colors[0]}], (d) => `${fmt(d.caught)} (${P(d.share_pct)})`,
  (d) => [['Caught leavers', fmt(d.caught)], ['Share of caught leavers', P(d.share_pct)]]));

const fillTable = (tb, src, cols, limit) => {
  const s = dash.data(src); tb.replaceChildren();
  if (s.status !== 'ok' || !s.data) { const td = tb.insertRow().insertCell(); td.colSpan = cols.length; td.textContent = s.status === 'error' ? 'This table could not load its data.' : '—'; return; }
  for (const r of s.data.slice(0, limit)) {
    const tr = tb.insertRow(); tr.dataset.key = encodeURIComponent(String(r[cols[0][0]]));
    for (const [c, kind] of cols) { const td = tr.insertCell(), v = r[c]; if (kind === 'l') td.className = 'l';
      td.textContent = v == null || v === '' ? '—' : kind === 'id' ? String(v) : kind === 'pct' ? d3.format('.1f')(v) : kind === 'pct2' ? d3.format('.2f')(v) : typeof v === 'number' ? fmt(v) : v; }
  }
};
dash.draw('catch-day', (el) => cpHBars(el, 'caught_by_day', 'checkpoint', [{key: 'caught', color: dash.colors[0]}],
  (d) => `${fmt(d.caught)} (${P(d.caught_pct)} of leavers)`,
  (d) => [['Leavers caught so far', fmt(d.caught)], ['Share of all leavers', P(d.caught_pct)], [`Already asked before day ${d.day}`, fmt(d.asked_before)], ['Leavers within 90 days', fmt(d.leavers)]],
  (d) => 'Caught = flagged on a checkpoint up to this day, before asking.'));
dash.draw('share-table', (tb) => fillTable(tb, 'share_table', [['share_pct'], ['calls'], ['flagged'], ['caught'], ['precision_pct', 'pct'], ['recall_pct', 'pct'], ['accuracy_pct', 'pct'], ['early30_pct', 'pct'], ['early45_pct', 'pct']], 10));
const pickPct = (name, src, test, f) => dash.draw(name, (el) => {
  const s = dash.data(src); el.classList.remove('dash-skeleton');
  const r = s.status === 'ok' && s.data ? s.data.find(test) : null; el.textContent = r ? d3.format('.1f')(r[f]).replace(/\.0$/, '') : '—';
});
pickPct('s-d30', 'cohort_funnel', (r) => r.key === 'early30', 'pct_label');
pickPct('s-d45', 'cohort_funnel', (r) => r.key === 'early45', 'pct_label');
dash.draw('seg-table', (tb) => fillTable(tb, 'segments', [['segment', 'l'], ['customers'], ['leavers'], ['leave_rate_pct', 'pct'], ['caught'], ['missed'], ['recall_pct', 'pct'], ['flagged'], ['false_alarms'], ['precision_pct', 'pct']], 1000));
const EXPLORER_LIMIT = 300;
dash.draw('explorer', (tb) => fillTable(tb, 'explorer', [['customer'], ['user_id', 'id'], ['status', 'l'], ['leave_day'], ['first_flag_day'], ['days_before'], ['lead_bucket', 'l'], ['warn_day'], ['best_rank_pct', 'pct2'], ['reason', 'l'], ['platform', 'l'], ['city', 'l'], ['basket', 'l'], ['rent', 'l'], ['later', 'l']], EXPLORER_LIMIT));
dash.draw('explorer-count', (el) => {
  const s = dash.data('explorer'); el.classList.remove('dash-skeleton');
  if (s.status !== 'ok' || !s.data) { el.textContent = '—'; return; }
  el.textContent = s.data.length > EXPLORER_LIMIT ? `Showing the ${fmt(EXPLORER_LIMIT)} riskiest of ${fmt(s.data.length)} customers. Download every row from Sources.` : `${fmt(s.data.length)} customers.`;
});

// ---- how-early distribution: histogram of days before asking, tails shaded, median line ----
const REGION_COLOR = (r) => (r === 'left' ? dash.colors[1] : r === 'right' ? dash.colors[0] : dash.colors[2]);
dash.draw('lead-hist', (el) => {
  const res = dash.data('lead_hist'), sm = dash.data('lead_summary'); el.replaceChildren();
  if (res.status === 'error') return msgIn(el, 'This chart could not load its data.');
  if (res.status !== 'ok' || !res.data || !res.data.length) return msgIn(el, '—');
  const rows = res.data, s = sm.status === 'ok' && sm.data && sm.data.length ? sm.data[0] : null;
  if (!s || !s.caught) return msgIn(el, 'No churner was caught in this group at this call share.');
  const W = Math.max(el.clientWidth, 300), H = 280, m = {t: 34, r: 10, b: 40, l: 42};
  const x = d3.scaleLinear().domain([0, 80]).range([m.l, W - m.r]);
  const y = d3.scaleLinear().domain([0, d3.max(rows, (d) => d.count) || 1]).nice().range([H - m.b, m.t]);
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img')
    .attr('aria-label', `Caught churners by days before asking: median ${s.median} days; ${s.left} caught under 15 days before, ${s.right} caught 45 or more days before`);
  const band = (lo, hi, label, anchor) => {
    svg.append('rect').attr('x', x(lo)).attr('width', x(hi) - x(lo)).attr('y', m.t - 26).attr('height', H - m.b - m.t + 26).style('fill', 'var(--cds-border)').style('opacity', '0.35');
    svg.append('text').attr('class', 'cp-cat').attr('x', anchor === 'start' ? x(lo) + 6 : x(hi) - 6).attr('y', m.t - 12).attr('text-anchor', anchor).text(label);
  };
  band(0, 15, 'Left tail: caught late', 'start'); band(45, 80, 'Right tail: caught early', 'end');
  svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(4).tickSize(-(W - m.l - m.r)).tickFormat(d3.format(',')))
    .call((g) => g.select('.domain').remove()).call((g) => g.selectAll('line').style('stroke', 'var(--cds-border)').style('stroke-opacity', '0.6'));
  svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickValues([0, 15, 30, 45, 60, 75]).tickSizeOuter(0))
    .call((g) => g.select('.domain').style('stroke', 'var(--cds-border)')).call((g) => g.selectAll('line').style('stroke', 'var(--cds-border)'));
  svg.append('text').attr('x', (m.l + W - m.r) / 2).attr('y', H - 6).attr('text-anchor', 'middle').text('Days before asking to return (first flag)');
  svg.append('text').attr('transform', `translate(12,${(m.t + H - m.b) / 2}) rotate(-90)`).attr('text-anchor', 'middle').text('Churners caught');
  const g = svg.selectAll('g.b').data(rows).join('g').attr('class', 'b');
  g.append('rect').attr('x', (d) => x(d.lo) + 1).attr('width', (d) => Math.max(1, x(d.hi + 1) - x(d.lo) - 2)).attr('y', (d) => y(d.count))
    .attr('height', (d) => Math.max(0, y(0) - y(d.count))).attr('rx', 2).each(function (d) { this.style.fill = REGION_COLOR(d.region); });
  const mx = x(s.median);
  svg.append('line').attr('x1', mx).attr('x2', mx).attr('y1', m.t - 2).attr('y2', H - m.b).style('stroke', 'var(--color-fg)').style('stroke-width', '1.5').style('stroke-dasharray', '4 3');
  svg.append('text').attr('class', 'cp-cat').attr('x', mx + 5).attr('y', m.t + 10).text(`median ${d3.format('.0f')(s.median)} days`);
  const tip = tipBox(el);
  g.append('rect').attr('x', (d) => x(d.lo)).attr('width', (d) => x(d.hi + 1) - x(d.lo)).attr('y', m.t).attr('height', H - m.b - m.t).style('fill', 'transparent')
    .on('mousemove', (ev, d) => showTip(tip, el, ev, `${d.bin} days before asking`, [['Churners caught', fmt(d.count)], ['Share of caught churners', P(d.share_pct)], [`Caught at least ${d.lo} days before`, P(d.at_least_pct)]],
      d.region === 'left' ? 'Left tail: flagged less than 15 days before they asked.' : d.region === 'right' ? 'Right tail: flagged 45 or more days before they asked.' : 'Middle: flagged 15 to 44 days before they asked.'))
    .on('mouseleave', () => tip.attr('hidden', true));
});
dash.draw('lead-legend', (el) => {
  const sm = dash.data('lead_summary'); el.replaceChildren(); el.classList.remove('dash-skeleton');
  const s = sm.status === 'ok' && sm.data && sm.data.length ? sm.data[0] : null; if (!s) { el.textContent = '—'; return; }
  for (const [r, label, n, pct] of [['left', 'Left tail, under 15 days', s.left, s.left_pct], ['middle', '15 to 44 days', s.middle, s.middle_pct], ['right', 'Right tail, 45+ days', s.right, s.right_pct]]) {
    const sp = document.createElement('span'), sw = document.createElement('i'); sw.className = 'cp-sw'; sw.style.background = REGION_COLOR(r);
    sp.append(sw, `${label}: ${fmt(n)} (${P(pct)})`); el.append(sp);
  }
});
dash.draw('lead-sentence', (el) => {
  const sm = dash.data('lead_summary'); el.classList.remove('dash-skeleton');
  const s = sm.status === 'ok' && sm.data && sm.data.length ? sm.data[0] : null;
  el.textContent = !s || !s.caught ? '—' : `At the riskiest ${s.share_pct}%, ${fmt(s.caught)} of ${fmt(s.churners)} churners were caught before they asked. Half were flagged ${d3.format('.0f')(s.median)} or more days ahead (mean ${s.mean}); the middle half were flagged between ${s.p25} and ${s.p75} days before asking.`;
});
dash.draw('lead-curve', (tb) => fillTable(tb, 'lead_curve', [['days'], ['caught'], ['precision_pct', 'pct'], ['recall_pct', 'pct'], ['accuracy_pct', 'pct']], 20));
