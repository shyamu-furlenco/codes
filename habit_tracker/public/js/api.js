// Thin client for the local JSON API. Saves are debounced; the frontend
// state object is the source of truth and is pushed wholesale.
'use strict';

const API = {
  async load() {
    const res = await fetch('/api/data');
    if (!res.ok) throw new Error('Failed to load data');
    return res.json(); // { data, dataPath }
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
      const res = await fetch('/api/data', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      });
      if (!res.ok) throw new Error((await res.json()).error || 'save failed');
      setSaveStatus('saved');
    } catch (e) {
      setSaveStatus('error');
      toast('⚠️ Save failed: ' + e.message);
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
