// Storage layer with two modes, picked automatically at startup:
//   'server' — the local Node server is reachable: data lives in its JSON file
//              (Drive-syncable). localStorage keeps a mirror as a safety net.
//   'local'  — no server (installed PWA on a phone, static hosting): data
//              lives entirely on-device in localStorage.
// Saves are debounced; the frontend state object is pushed wholesale.
'use strict';

const LS_KEY = 'habitTrackerData';

const API = {
  mode: 'local',

  async load() {
    try {
      const ctrl = new AbortController();
      const t = setTimeout(() => ctrl.abort(), 3000);
      const res = await fetch('/api/data', { signal: ctrl.signal });
      clearTimeout(t);
      if (res.ok) {
        const body = await res.json();
        if (body && body.data && Array.isArray(body.data.habits)) {
          API.mode = 'server';
          localStorage.setItem(LS_KEY, JSON.stringify(body.data)); // mirror
          return { data: body.data, dataPath: body.dataPath, mode: 'server' };
        }
      }
    } catch { /* no server — fall through to on-device storage */ }

    API.mode = 'local';
    let data = null;
    try { data = JSON.parse(localStorage.getItem(LS_KEY)); } catch { /* corrupt — start fresh */ }
    if (!data || !Array.isArray(data.habits)) {
      data = { version: 1, settings: { theme: 'midnight', weekStartsOn: 1 }, habits: [], entries: {} };
    }
    return { data, dataPath: null, mode: 'local' };
  },

  _saveTimer: null,

  // Debounced save — many quick toggles collapse into one write.
  save(data) {
    clearTimeout(API._saveTimer);
    setSaveStatus('saving');
    API._saveTimer = setTimeout(() => API.saveNow(data), 500);
  },

  async saveNow(data) {
    clearTimeout(API._saveTimer);
    try {
      localStorage.setItem(LS_KEY, JSON.stringify(data));
    } catch (e) {
      if (API.mode === 'local') {
        setSaveStatus('error');
        toast('⚠️ Save failed: ' + e.message);
        return;
      }
    }
    if (API.mode === 'local') { setSaveStatus('saved'); return; }

    try {
      const res = await fetch('/api/data', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      });
      if (!res.ok) throw new Error((await res.json()).error || 'save failed');
      setSaveStatus('saved');
    } catch (e) {
      setSaveStatus('error');
      toast('⚠️ Server save failed (kept on device): ' + e.message);
    }
  },

  async setDataPath(path) {
    const res = await fetch('/api/datapath', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path }),
    });
    const body = await res.json();
    if (!res.ok) throw new Error(body.error || 'failed to move data file');
    return body.dataPath;
  },
};

function setSaveStatus(status) {
  const el = document.getElementById('save-indicator');
  if (!el) return;
  el.className = 'save-indicator' + (status === 'saving' ? ' saving' : status === 'error' ? ' error' : '');
  el.title = status === 'saving' ? 'Saving…' : status === 'error' ? 'Save failed!' : 'All changes saved';
}
