// 90-day churn (churn_90d v1-90d). Every calculation applies the optional focus filter first, then counts a checkpoint score only if it
// was taken before the customer asked to return (checkpoint day <= request day). Checkpoints: days 15, 30, 45, 60, 75; a customer is
// flagged on a checkpoint when their score is inside the riskiest share of the customers active that day. Both rules are repeated inside each one so readers can check them.
dash.calc('kpi', {
  inputs: ['customers'], title: 'Headline: caught, missed, false alarms',
  description: 'Flagged = a checkpoint score before asking inside the riskiest share of that day\'s active customers.',
  fn: (customers) => {
    const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
    const share = Number(p.share ?? 2), days = [15, 30, 45, 60, 75];
    const seen = (r) => days.filter((d) => r[`pct_d${d}`] != null && (Number(r.leaver) !== 1 || d <= Number(r.leave_day)));
    let flagged = 0, caught = 0, leavers = 0;
    for (const r of rows) { const f = seen(r).some((d) => Number(r[`pct_d${d}`]) <= share), l = Number(r.leaver) === 1; if (f) flagged++; if (l) leavers++; if (f && l) caught++; }
    return [{share_pct: share, joiners: rows.length, leavers, flagged, caught, missed: leavers - caught, false_alarms: flagged - caught,
      precision_pct: flagged ? Math.round(1000 * caught / flagged) / 10 : 0, recall_pct: leavers ? Math.round(1000 * caught / leavers) / 10 : 0}];
  }
});

dash.calc('timing', {
  inputs: ['customers'], title: 'How many leave, and when', description: 'Joiners, leavers within 90 days, and the median request day.',
  fn: (customers) => {
    const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
    const days = rows.filter((r) => Number(r.leaver) === 1).map((r) => Number(r.leave_day)).sort((a, b) => a - b);
    const m = days.length ? (days.length % 2 ? days[(days.length - 1) / 2] : (days[days.length / 2 - 1] + days[days.length / 2]) / 2) : null;
    return [{joiners: rows.length, leavers: days.length, leave_rate_pct: rows.length ? Math.round(1000 * days.length / rows.length) / 10 : 0,
      one_in: days.length ? Math.round(rows.length / days.length) : null, median_day: m}];
  }
});

dash.calc('leaver_funnel', {
  inputs: ['customers'], title: 'Leaver funnel', description: 'Leavers narrowed step by step to those flagged before they asked.',
  fn: (customers) => {
    const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
    const share = Number(p.share ?? 2), days = [15, 30, 45, 60, 75];
    const seen = (r) => days.filter((d) => r[`pct_d${d}`] != null && d <= Number(r.leave_day));
    const s1 = rows.filter((r) => Number(r.leaver) === 1), s2 = s1.filter((r) => seen(r).length > 0), s3 = s2.filter((r) => r.warn_day != null);
    const s4 = s3.filter((r) => seen(r).some((d) => d > Number(r.warn_day))), s5 = s4.filter((r) => seen(r).some((d) => Number(r[`pct_d${d}`]) <= share));
    const steps = [['Asked to return within 90 days', s1.length, ''], ['Scored at least once before asking', s2.length, 'asked before the first checkpoint (days 0 to 14)'],
      ['Opened the return pages before asking', s3.length, 'gave no warning in the app'], ['Warning came before a checkpoint', s4.length, 'opened the return pages only after their last checkpoint'],
      ['Flagged before asking', s5.length, 'warning seen, but risk score stayed below the cut']];
    return steps.map(([step, n, why], i) => ({step, customers: n, pct_of_first: steps[0][1] ? Math.round(1000 * n / steps[0][1]) / 10 : 0,
      pct_of_previous: i && steps[i - 1][1] ? Math.round(1000 * n / steps[i - 1][1]) / 10 : 100, dropped: i ? steps[i - 1][1] - n : 0, why_dropped: why}));
  }
});

dash.calc('flagged_funnel', {
  inputs: ['customers'], title: 'Flagged-customer funnel', description: 'Everyone flagged, narrowed to those who left at any time and those who left within 90 days.',
  fn: (customers) => {
    const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
    const share = Number(p.share ?? 2), days = [15, 30, 45, 60, 75];
    const fl = rows.filter((r) => days.some((d) => r[`pct_d${d}`] != null && (Number(r.leaver) !== 1 || d <= Number(r.leave_day)) && Number(r[`pct_d${d}`]) <= share));
    const any = fl.filter((r) => r.later !== 'Still renting'), d90 = any.filter((r) => Number(r.leaver) === 1);
    const steps = [['Flagged before asking', fl.length, ''], ['Left at any time', any.length, 'still renting on 1 Dec 2026'], ['Left within 90 days', d90.length, 'left after day 90']];
    return steps.map(([step, n, why], i) => ({step, customers: n, pct_of_first: steps[0][1] ? Math.round(1000 * n / steps[0][1]) / 10 : 0,
      pct_of_previous: i && steps[i - 1][1] ? Math.round(1000 * n / steps[i - 1][1]) / 10 : 100, dropped: i ? steps[i - 1][1] - n : 0, why_dropped: why}));
  }
});

dash.calc('leaver_outcome', {
  inputs: ['customers'], title: 'Every leaver by outcome', description: 'Caught, or the first reason the model missed the leaver.',
  fn: (customers) => {
    const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
    const share = Number(p.share ?? 2), days = [15, 30, 45, 60, 75];
    const status = (r) => { const sd = days.filter((d) => r[`pct_d${d}`] != null && d <= Number(r.leave_day));
      if (sd.some((d) => Number(r[`pct_d${d}`]) <= share)) return 'Caught';
      if (!sd.length) return 'Missed: asked before the first checkpoint';
      if (r.warn_day == null) return 'Missed: no warning in the app';
      if (!sd.some((d) => d > Number(r.warn_day))) return 'Missed: warned after the last checkpoint';
      return 'Missed: warning seen, risk score below the cut'; };
    const order = ['Caught', 'Missed: warning seen, risk score below the cut', 'Missed: warned after the last checkpoint', 'Missed: no warning in the app', 'Missed: asked before the first checkpoint'];
    const c = Object.fromEntries(order.map((o) => [o, 0])); let n = 0;
    for (const r of rows) if (Number(r.leaver) === 1) { c[status(r)]++; n++; }
    return order.map((o) => ({status: o, customers: c[o], share_pct: n ? Math.round(1000 * c[o] / n) / 10 : 0}));
  }
});

dash.calc('missed_closeness', {
  inputs: ['customers'], title: 'How close missed leavers came', description: 'Missed leavers scored before asking, by how much larger the call list would need to be.',
  fn: (customers) => {
    const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
    const share = Number(p.share ?? 2), days = [15, 30, 45, 60, 75];
    const bins = ['Up to 2 times the list', '2 to 5 times', '5 to 10 times', 'More than 10 times'], c = Object.fromEntries(bins.map((b) => [b, 0])); let n = 0;
    for (const r of rows) {
      if (Number(r.leaver) !== 1) continue;
      const v = days.filter((d) => r[`pct_d${d}`] != null && d <= Number(r.leave_day)).map((d) => Number(r[`pct_d${d}`]));
      if (!v.length) continue; const best = Math.min(...v); if (best <= share) continue;
      const k = best / share; n++; c[k <= 2 ? bins[0] : k <= 5 ? bins[1] : k <= 10 ? bins[2] : bins[3]]++;
    }
    return bins.map((b) => ({gap: b, customers: c[b], share_pct: n ? Math.round(1000 * c[b] / n) / 10 : 0}));
  }
});

dash.calc('segments', {
  inputs: ['customers'], title: 'Caught, missed and false alarms by segment', description: 'The headline counts for each value of the comparison chosen in the card.',
  fn: (customers) => {
    const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
    const share = Number(p.share ?? 2), dim = p.cmp || 'platform', days = [15, 30, 45, 60, 75], g = new Map();
    for (const r of rows) {
      const k = r[dim] ?? 'Unknown'; if (!g.has(k)) g.set(k, {segment: k, customers: 0, leavers: 0, caught: 0, flagged: 0});
      const s = g.get(k), l = Number(r.leaver) === 1;
      const f = days.some((d) => r[`pct_d${d}`] != null && (!l || d <= Number(r.leave_day)) && Number(r[`pct_d${d}`]) <= share);
      s.customers++; if (l) s.leavers++; if (f) s.flagged++; if (f && l) s.caught++;
    }
    return [...g.values()].map((s) => ({...s, missed: s.leavers - s.caught, false_alarms: s.flagged - s.caught, leave_rate_pct: Math.round(1000 * s.leavers / s.customers) / 10,
      recall_pct: s.leavers ? Math.round(1000 * s.caught / s.leavers) / 10 : 0, precision_pct: s.flagged ? Math.round(1000 * s.caught / s.flagged) / 10 : 0})).sort((a, b) => b.customers - a.customers);
  }
});

const leaverGroup = (title, key, order, binOf) => dash.calc(key, {
  inputs: ['customers'], title, description: `${title}: leavers caught and missed.`,
  fn: (customers) => {
    const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
    const share = Number(p.share ?? 2), days = [15, 30, 45, 60, 75], g = new Map((order || []).map((o) => [o, {group: o, leavers: 0, caught: 0}]));
    for (const r of rows) {
      if (Number(r.leaver) !== 1) continue; const k = binOf(r); if (k == null) continue;
      if (!g.has(k)) g.set(k, {group: k, leavers: 0, caught: 0});
      const s = g.get(k); s.leavers++;
      if (days.some((d) => r[`pct_d${d}`] != null && d <= Number(r.leave_day) && Number(r[`pct_d${d}`]) <= share)) s.caught++;
    }
    const out = [...g.values()].map((s) => ({...s, missed: s.leavers - s.caught, recall_pct: s.leavers ? Math.round(1000 * s.caught / s.leavers) / 10 : 0}));
    return order ? out : out.sort((a, b) => b.leavers - a.leavers);
  }
});
leaverGroup('By warning in the app', 'by_warning', ['30+ days ahead', '7-29 days ahead', '1-6 days ahead', 'No warning in the app'], (r) => r.warning || null);
leaverGroup('By stated reason', 'by_reason', null, (r) => r.reason || 'Not matched');
leaverGroup('By day they asked', 'by_week', ['Days 0-14', 'Days 15-29', 'Days 30-44', 'Days 45-59', 'Days 60-74', 'Days 75-90'],
  (r) => { const d = Number(r.leave_day); return d <= 14 ? 'Days 0-14' : d <= 29 ? 'Days 15-29' : d <= 44 ? 'Days 30-44' : d <= 59 ? 'Days 45-59' : d <= 74 ? 'Days 60-74' : 'Days 75-90'; });

dash.calc('notice', {
  inputs: ['customers'], title: 'Days before asking, caught leavers', description: 'Caught leavers by days from the first checkpoint they were flagged on to their return request: 60+, 45-59, 30-44, 15-29, under 15.',
  fn: (customers) => {
    const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
    const share = Number(p.share ?? 2), days = [15, 30, 45, 60, 75];
    const bins = ['60+ days', '45-59 days', '30-44 days', '15-29 days', 'Under 15 days'], c = Object.fromEntries(bins.map((b) => [b, 0])); let n = 0;
    for (const r of rows) {
      if (Number(r.leaver) !== 1) continue;
      const first = days.find((d) => r[`pct_d${d}`] != null && d <= Number(r.leave_day) && Number(r[`pct_d${d}`]) <= share); if (first == null) continue;
      const g = Number(r.leave_day) - first; n++; c[g >= 60 ? bins[0] : g >= 45 ? bins[1] : g >= 30 ? bins[2] : g >= 15 ? bins[3] : bins[4]]++;
    }
    return bins.map((b) => ({notice: b, caught: c[b], share_pct: n ? Math.round(1000 * c[b] / n) / 10 : 0}));
  }
});

dash.calc('explorer', {
  inputs: ['customers'], title: 'Customer explorer', description: 'Customers in the group chosen on the page, with why each leaver was missed.',
  fn: (customers) => {
    const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
    const share = Number(p.share ?? 2), view = p.view ?? 'missed', days = [15, 30, 45, 60, 75], out = [];
    for (const r of rows) {
      const l = Number(r.leaver) === 1, sd = days.filter((d) => r[`pct_d${d}`] != null && (!l || d <= Number(r.leave_day)));
      const ranks = sd.map((d) => Number(r[`pct_d${d}`])), best = ranks.length ? Math.min(...ranks) : null;
      const first = sd.find((d) => Number(r[`pct_d${d}`]) <= share) ?? null, f = first != null;
      const status = l ? (f ? 'Caught' : !sd.length ? 'Missed: asked before the first checkpoint' : r.warn_day == null ? 'Missed: no warning in the app'
        : !sd.some((d) => d > Number(r.warn_day)) ? 'Missed: warned after the last checkpoint' : 'Missed: warning seen, risk score below the cut') : (f ? 'False alarm' : 'Not flagged');
      const gap = l && f ? Number(r.leave_day) - first : null;
      const bucket = !l ? '' : f ? (gap >= 60 ? '60+ days before' : gap >= 45 ? '45-59 days before' : gap >= 30 ? '30-44 days before' : gap >= 15 ? '15-29 days before' : 'Under 15 days before') : 'Not caught';
      const BV = {b60: '60+ days before', b45: '45-59 days before', b30: '30-44 days before', b15: '15-29 days before', b0: 'Under 15 days before'};
      if (!(BV[view] ? bucket === BV[view] : view === 'all' ? l : view === 'missed' ? l && !f : view === 'caught' ? l && f : !l && f)) continue;
      out.push({customer: r.customer, user_id: r.user_id ?? null, status, leave_day: l ? Number(r.leave_day) : null, warn_day: r.warn_day == null ? null : Number(r.warn_day), first_flag_day: first, days_before: gap, lead_bucket: bucket,
        best_rank_pct: best == null ? null : Math.round(best * 100) / 100, reason: r.reason || '', platform: r.platform, city: r.city, basket: r.basket, rent: r.rent, later: r.later});
    }
    return out.sort((a, b) => (b.days_before ?? -1) - (a.days_before ?? -1) || (a.best_rank_pct ?? 999) - (b.best_rank_pct ?? 999));
  }
});

dash.calc('caught_by_day', {
  inputs: ['customers'], title: 'Caught by checkpoint day (days after joining)', description: 'Leavers flagged before asking on any checkpoint up to that day after joining, as a share of all leavers within 90 days. This counts days after joining, not days before asking.',
  fn: (customers) => {
    const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
    const share = Number(p.share ?? 2), days = [15, 30, 45, 60, 75], L = rows.filter((r) => Number(r.leaver) === 1);
    const first = L.map((r) => days.find((d) => r[`pct_d${d}`] != null && d <= Number(r.leave_day) && Number(r[`pct_d${d}`]) <= share) ?? null);
    return days.map((d) => { const caught = first.filter((f) => f != null && f <= d).length, gone = L.filter((r) => Number(r.leave_day) < d).length;
      return {checkpoint: `By day ${d} after joining`, day: d, caught, caught_pct: L.length ? Math.round(1000 * caught / L.length) / 10 : 0,
        asked_before: gone, leavers: L.length}; });
  }
});

dash.calc('share_table', {
  inputs: ['customers'], title: 'Scores at every call share', description: 'Per customer: calls, flagged, caught, precision, recall, accuracy, and flagged 30+ / 45+ days before asking, for the riskiest 1, 2, 5, 10 and 20% at each checkpoint.',
  fn: (customers) => {
    const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
    const days = [15, 30, 45, 60, 75], nL = rows.filter((r) => Number(r.leaver) === 1).length;
    return [1, 2, 5, 10, 20].map((share) => {
      let calls = 0, flagged = 0, caught = 0, early45 = 0, early30 = 0;
      for (const r of rows) {
        const l = Number(r.leaver) === 1, sd = days.filter((d) => r[`pct_d${d}`] != null && (!l || d <= Number(r.leave_day)) && Number(r[`pct_d${d}`]) <= share);
        calls += sd.length; if (!sd.length) continue; flagged++;
        if (l) { caught++; const g = Number(r.leave_day) - sd[0]; if (g >= 30) early30++; if (g >= 45) early45++; }
      }
      const tn = rows.length - flagged - (nL - caught);
      return {share_pct: share, calls, flagged, caught, precision_pct: flagged ? Math.round(1000 * caught / flagged) / 10 : 0, recall_pct: nL ? Math.round(1000 * caught / nL) / 10 : 0,
        accuracy_pct: rows.length ? Math.round(1000 * (caught + tn) / rows.length) / 10 : 0, early30_pct: nL ? Math.round(1000 * early30 / nL) / 10 : 0, early45_pct: nL ? Math.round(1000 * early45 / nL) / 10 : 0};
    });
  }
});

dash.calc('cohort_funnel', {
  inputs: ['customers'], title: 'July cohort funnel: joined, churned within 90 days, caught, caught 30+ days before asking, caught 45+ days before asking',
  description: 'Joiners of the month, those who asked to return within 90 days, and those the model flagged at least 30 / 45 days before they asked (request day minus the first checkpoint they were flagged on = the time the team has to act).',
  fn: (customers) => {
    const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
    const share = Number(p.share ?? 2), days = [15, 30, 45, 60, 75], L = rows.filter((r) => Number(r.leaver) === 1);
    const first = L.map((r) => days.find((d) => r[`pct_d${d}`] != null && d <= Number(r.leave_day) && Number(r[`pct_d${d}`]) <= share) ?? null);
    // days before asking = request day - first checkpoint flagged on (the earliest flag gives the most time to act)
    const lead = first.map((f, i) => (f == null ? null : Number(L[i].leave_day) - f));
    const caught = lead.filter((g) => g != null).length, e30 = lead.filter((g) => g != null && g >= 30).length, e45 = lead.filter((g) => g != null && g >= 45).length;
    const pc = (n, d) => (d ? Math.round(1000 * n / d) / 10 : 0);
    const steps = [
      ['joined', 'Joined in July 2026', rows.length, null, '', ''],
      ['churned', 'Churned within 90 days', L.length, pc(L.length, rows.length), 'of joiners', 'did not ask to return within 90 days'],
      ['caught', 'Caught by the model', caught, pc(caught, L.length), 'of churners', 'never flagged before they asked'],
      ['early30', 'Flagged 30+ days before asking', e30, pc(e30, L.length), 'of churners', 'flagged less than 30 days before they asked'],
      ['early45', 'Flagged 45+ days before asking', e45, pc(e45, L.length), 'of churners', 'flagged 30 to 44 days before they asked']];
    return steps.map(([key, step, n, lp, lof, why], i) => ({key, step, customers: n, pct_label: lp, pct_of: lof, pct_of_first: pc(n, steps[0][2]),
      pct_of_previous: i ? pc(n, steps[i - 1][2]) : 100, dropped: i ? steps[i - 1][2] - n : 0, why_dropped: why, share_pct: share}));
  }
});

dash.calc('lead_buckets', {
  inputs: ['customers'], title: 'Every churner by days before asking',
  description: 'Each customer who asked to return within 90 days, by how many days before the request the model first flagged them (request day minus the first checkpoint flagged on), or why they were not caught.',
  fn: (customers) => {
    const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
    const share = Number(p.share ?? 2), days = [15, 30, 45, 60, 75];
    const order = [['Caught 60+ days before', 'e.g. asked on day 85, flagged on day 15 (70 days)'], ['Caught 45-59 days before', 'e.g. asked on day 85, flagged on day 30 (55 days)'],
      ['Caught 30-44 days before', 'e.g. asked on day 85, flagged on day 45 (40 days)'], ['Caught 15-29 days before', 'e.g. asked on day 85, flagged on day 60 (25 days)'],
      ['Caught under 15 days before', 'e.g. asked on day 85, flagged on day 75 (10 days)'], ['Not caught', 'scored before asking but never inside the cut'],
      ['Asked before the first checkpoint', 'asked to return before day 15'], ['Not scored', 'no checkpoint row (not eligible)']];
    const c = Object.fromEntries(order.map(([o]) => [o, 0])); let n = 0;
    for (const r of rows) {
      if (Number(r.leaver) !== 1) continue; n++;
      const ld = Number(r.leave_day), sd = days.filter((d) => r[`pct_d${d}`] != null && d <= ld), first = sd.find((d) => Number(r[`pct_d${d}`]) <= share);
      const k = first != null ? ((g) => (g >= 60 ? order[0][0] : g >= 45 ? order[1][0] : g >= 30 ? order[2][0] : g >= 15 ? order[3][0] : order[4][0]))(ld - first)
        : sd.length ? order[5][0] : ld < 15 ? order[6][0] : order[7][0];
      c[k]++;
    }
    return order.map(([group, example]) => ({group, churners: c[group], share_pct: n ? Math.round(1000 * c[group] / n) / 10 : 0, example}));
  }
});

// ---- how early: days before asking for caught churners (request day - first checkpoint flagged on) ----
const leadOf = (customers) => {
  const p = dash.params(), rows = p.fdim && p.fval ? customers.filter((r) => String(r[p.fdim]) === String(p.fval)) : customers;
  const share = Number(p.share ?? 2), days = [15, 30, 45, 60, 75], lead = []; let flagged = 0, churners = 0, tn = 0;
  for (const r of rows) {
    const l = Number(r.leaver) === 1, sd = days.filter((d) => r[`pct_d${d}`] != null && (!l || d <= Number(r.leave_day)) && Number(r[`pct_d${d}`]) <= share);
    if (l) churners++; if (sd.length) flagged++; else if (!l) tn++;
    if (l && sd.length) lead.push(Number(r.leave_day) - sd[0]);
  }
  return {lead: lead.sort((a, b) => a - b), flagged, churners, tn, n: rows.length, share};
};
dash.calc('lead_hist', {
  inputs: ['customers'], title: 'How early we caught them: distribution',
  description: 'Caught churners by days before asking (request day minus the first checkpoint flagged on), in 5-day groups; left tail = under 15 days (caught late), right tail = 45+ days (caught early).',
  fn: (customers) => {
    const {lead} = leadOf(customers), n = lead.length, out = [];
    for (let lo = 0; lo <= 75; lo += 5) {
      const hi = lo === 75 ? 90 : lo + 4, count = lead.filter((g) => g >= lo && g <= hi).length;
      out.push({bin: lo === 75 ? '75+' : `${lo}-${hi}`, lo, hi: lo === 75 ? 79 : hi, count, share_pct: n ? Math.round(1000 * count / n) / 10 : 0,
        at_least_pct: n ? Math.round(1000 * lead.filter((g) => g >= lo).length / n) / 10 : 0, region: lo < 15 ? 'left' : lo >= 45 ? 'right' : 'middle'});
    }
    return out;
  }
});
dash.calc('lead_summary', {
  inputs: ['customers'], title: 'How early we caught them: summary', description: 'Median, mean, middle half and the two tails of days before asking, for caught churners.',
  fn: (customers) => {
    const {lead, churners, share} = leadOf(customers), n = lead.length;
    const q = (f) => (n ? lead[Math.min(n - 1, Math.floor(f * (n - 1) + 0.5))] : null);
    const left = lead.filter((g) => g < 15).length, right = lead.filter((g) => g >= 45).length;
    return [{share_pct: share, caught: n, churners, median: n ? (n % 2 ? lead[(n - 1) / 2] : (lead[n / 2 - 1] + lead[n / 2]) / 2) : null,
      mean: n ? Math.round(10 * lead.reduce((a, b) => a + b, 0) / n) / 10 : null, p25: q(0.25), p75: q(0.75),
      left, left_pct: n ? Math.round(1000 * left / n) / 10 : 0, middle: n - left - right, middle_pct: n ? Math.round(1000 * (n - left - right) / n) / 10 : 0,
      right, right_pct: n ? Math.round(1000 * right / n) / 10 : 0}];
  }
});
dash.calc('lead_curve', {
  inputs: ['customers'], title: 'Scores by how early we caught them',
  description: 'For each N: churners flagged at least N days before asking; precision = those / everyone flagged; recall = those / all churners; accuracy = (those + non-churners never flagged) / all customers.',
  fn: (customers) => {
    const {lead, flagged, churners, tn, n} = leadOf(customers), out = [];
    for (let N = 0; N <= 75; N += 5) {
      const tp = lead.filter((g) => g >= N).length;
      out.push({days: N, caught: tp, precision_pct: flagged ? Math.round(1000 * tp / flagged) / 10 : 0, recall_pct: churners ? Math.round(1000 * tp / churners) / 10 : 0,
        accuracy_pct: n ? Math.round(1000 * (tp + tn) / n) / 10 : 0});
    }
    return out;
  }
});
