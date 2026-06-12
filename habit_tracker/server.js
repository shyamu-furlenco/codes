#!/usr/bin/env node
/**
 * Habit Tracker — zero-dependency local server.
 * Run: node server.js   (no npm install needed)
 *
 * Serves the frontend from ./public and a small JSON API.
 * Data lives in a single JSON file (default ./data/habits.json) which can be
 * relocated — e.g. into a Google Drive folder — via the Settings UI.
 */
'use strict';

const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');

const ROOT = __dirname;
const PUBLIC_DIR = path.join(ROOT, 'public');
const CONFIG_PATH = path.join(ROOT, 'config.json');
const DEFAULT_DATA_PATH = path.join(ROOT, 'data', 'habits.json');
const BACKUP_DIR = path.join(ROOT, 'data', 'backups');
const PORT = Number(process.env.PORT) || 4321;
const MAX_BACKUPS = 5;
const MAX_BODY_BYTES = 20 * 1024 * 1024;

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.webmanifest': 'application/manifest+json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
  '.txt': 'text/plain; charset=utf-8',
  '.xml': 'application/xml; charset=utf-8',
  '.apk': 'application/vnd.android.package-archive',
};

function defaultData() {
  return {
    version: 1,
    settings: { theme: 'midnight', weekStartsOn: 1 },
    habits: [],
    entries: {},
  };
}

function expandHome(p) {
  if (p.startsWith('~')) return path.join(os.homedir(), p.slice(1));
  return p;
}

function readConfig() {
  try {
    return JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf8'));
  } catch {
    return {};
  }
}

function writeConfig(cfg) {
  fs.writeFileSync(CONFIG_PATH, JSON.stringify(cfg, null, 2));
}

function dataPath() {
  const cfg = readConfig();
  return cfg.dataPath ? expandHome(cfg.dataPath) : DEFAULT_DATA_PATH;
}

function readData() {
  const p = dataPath();
  try {
    return JSON.parse(fs.readFileSync(p, 'utf8'));
  } catch {
    const data = defaultData();
    writeData(data);
    return data;
  }
}

// Atomic write: temp file in the same directory, then rename.
function writeData(data) {
  const p = dataPath();
  fs.mkdirSync(path.dirname(p), { recursive: true });
  const tmp = p + '.tmp-' + process.pid;
  fs.writeFileSync(tmp, JSON.stringify(data, null, 2));
  fs.renameSync(tmp, p);
  rotateBackup(data);
}

// At most one backup per day, keep the newest MAX_BACKUPS.
function rotateBackup(data) {
  try {
    fs.mkdirSync(BACKUP_DIR, { recursive: true });
    const now = new Date();
    const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
    const target = path.join(BACKUP_DIR, `habits-${today}.json`);
    if (!fs.existsSync(target)) {
      fs.writeFileSync(target, JSON.stringify(data, null, 2));
      const files = fs.readdirSync(BACKUP_DIR).filter(f => f.startsWith('habits-')).sort();
      while (files.length > MAX_BACKUPS) fs.unlinkSync(path.join(BACKUP_DIR, files.shift()));
    }
  } catch (e) {
    console.error('backup failed:', e.message);
  }
}

function migrateDataPath(newPathRaw) {
  const newPath = expandHome(newPathRaw.trim());
  if (!path.isAbsolute(newPath)) throw new Error('Path must be absolute (start with / or ~)');
  if (!newPath.endsWith('.json')) throw new Error('Path must point to a .json file');
  const current = readData();
  fs.mkdirSync(path.dirname(newPath), { recursive: true });
  fs.writeFileSync(newPath, JSON.stringify(current, null, 2));
  writeConfig({ ...readConfig(), dataPath: newPathRaw.trim() });
  return newPath;
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];
    req.on('data', c => {
      size += c.length;
      if (size > MAX_BODY_BYTES) { reject(new Error('Body too large')); req.destroy(); return; }
      chunks.push(c);
    });
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    req.on('error', reject);
  });
}

function sendJSON(res, status, obj) {
  const body = JSON.stringify(obj);
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(body);
}

function serveStatic(req, res) {
  let urlPath = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (urlPath === '/') urlPath = '/index.html';
  const filePath = path.normalize(path.join(PUBLIC_DIR, urlPath));
  if (!filePath.startsWith(PUBLIC_DIR)) return sendJSON(res, 403, { error: 'forbidden' });
  fs.readFile(filePath, (err, buf) => {
    if (err) return sendJSON(res, 404, { error: 'not found' });
    res.writeHead(200, {
      'Content-Type': MIME[path.extname(filePath)] || 'application/octet-stream',
      'Cache-Control': 'no-cache',
    });
    res.end(buf);
  });
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x');
  try {
    if (url.pathname === '/api/data' && req.method === 'GET') {
      return sendJSON(res, 200, { data: readData(), dataPath: dataPath() });
    }
    if (url.pathname === '/api/data' && req.method === 'PUT') {
      const body = JSON.parse(await readBody(req));
      if (!body || typeof body !== 'object' || !Array.isArray(body.habits) || typeof body.entries !== 'object') {
        return sendJSON(res, 400, { error: 'Invalid data shape' });
      }
      writeData(body);
      return sendJSON(res, 200, { ok: true });
    }
    if (url.pathname === '/api/datapath' && req.method === 'POST') {
      const { path: newPath } = JSON.parse(await readBody(req));
      if (!newPath) return sendJSON(res, 400, { error: 'path required' });
      const resolved = migrateDataPath(newPath);
      return sendJSON(res, 200, { ok: true, dataPath: resolved });
    }
    if (url.pathname.startsWith('/api/')) return sendJSON(res, 404, { error: 'unknown endpoint' });
    return serveStatic(req, res);
  } catch (e) {
    return sendJSON(res, 500, { error: e.message });
  }
});

server.listen(PORT, '0.0.0.0', () => {
  const nets = os.networkInterfaces();
  let lan = null;
  for (const list of Object.values(nets)) {
    for (const ni of list || []) {
      if (ni.family === 'IPv4' && !ni.internal) { lan = ni.address; break; }
    }
    if (lan) break;
  }
  console.log('');
  console.log('  Habit Tracker is running');
  console.log(`  Local:   http://localhost:${PORT}`);
  if (lan) console.log(`  Phone:   http://${lan}:${PORT}  (same Wi-Fi)`);
  console.log(`  Data:    ${dataPath()}`);
  console.log('');
});
