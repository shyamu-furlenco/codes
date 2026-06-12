# ✦ Habit Tracker

A personal habit tracker that runs entirely on your Mac. **Zero dependencies, zero setup** — no npm install, no accounts, no cloud. Your data is a single JSON file you own.

## Quickstart (10 seconds)

**Option A — double-click** `start.command` in Finder.

**Option B — terminal:**

```bash
node server.js
```

Then open **http://localhost:4321**. That's it.

> Requires Node.js (any recent version). Check with `node -v`; install from https://nodejs.org if missing.

## Features

- **Today view** — tap to check off habits, +/- steppers for quantity goals (water, pages, minutes), daily note, progress bar, confetti when you finish everything 🎉
- **Week view** — 7-day grid; tap any past cell to backfill days you forgot to log
- **Stats** — current & best streaks, 7/30/90-day completion %, GitHub-style year heatmap per habit, check-ins by weekday
- **Habit library** — 60+ presets across 10 categories (Health, Fitness, Nutrition, Sleep, Mindfulness, Productivity, Learning, Finance, Social, Digital Wellbeing), plus fully custom habits with icon, color, frequency, and quantity goals
- **8 themes** — Midnight, Daylight, Ocean, Forest, Sunset, Rosé, Mono, Terminal — switch in Settings
- **Smart streaks** — a Mon/Wed/Fri habit skipped on Tuesday doesn't break the streak; "3× per week" habits track weekly streaks
- **Achievements & levels** — 13 badges (first check-in → 100-day iron-will streak) and an XP level that grows with every completion and perfect day
- **Personalize** — set your name for the greeting, use **any photo as the app background**, and toggle the daily motivational quote
- **Reminders** — give any habit a reminder time; notifies while the app is open
- **Share your streak** — one tap renders a streak card image you can share anywhere
- **Keyboard shortcuts** — `1–9` toggle today's habits, `t/w/s/m/g` switch views
- **Phone access** — the startup log prints a LAN URL; open it from your phone on the same Wi-Fi

## Android app

The hosted copy at **https://habit-tracker-roan-three.vercel.app** doubles as the Android app:

- **Download the APK**: https://habit-tracker-roan-three.vercel.app/get.html
- App UI changes ship with `vercel deploy --prod` from `public/` — no APK reinstall needed
- Rebuild the APK (icon/name/version changes only) with `npx @bubblewrap/cli build` in `android/` — the signing keystore + password live there (gitignored; **back them up**)
- To get the app ranked in Play Store search, publish it: see `store-listing/PLAY_STORE_LISTING.md` for the ready-made listing + steps

## Your data & Google Drive sync

All data lives in **one JSON file** — by default `data/habits.json`. The server writes it atomically and keeps the last 5 daily backups in `data/backups/`.

To sync it to Google Drive automatically:

1. Install [Google Drive for Desktop](https://www.google.com/drive/download/) (if you don't have it).
2. In the app: **Settings → Data file → Move**, and enter a path inside your Drive folder, e.g.

   ```
   ~/Library/CloudStorage/GoogleDrive-your.email@gmail.com/My Drive/habits.json
   ```

3. Done. The app keeps reading/writing that file, and Drive syncs it to the cloud on every change.

You can also **Export / Import** a JSON snapshot anytime from Settings.

## Project layout

```
server.js          zero-dependency Node server (static files + JSON API)
start.command      double-click launcher (macOS)
public/            the web app (vanilla HTML/CSS/JS, no build step)
data/habits.json   your data (created on first run)
data/backups/      last 5 daily backups
config.json        created only if you move the data file elsewhere
```

## API (used by the frontend)

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/data` | GET | Read full state + current data path |
| `/api/data` | PUT | Save full state (atomic write + daily backup) |
| `/api/datapath` | POST | Migrate the data file to a new location |

Runs on port `4321` by default — override with `PORT=5000 node server.js`.
