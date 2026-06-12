# Google Play Store Listing Kit — Habit Tracker

Everything below is ready to copy-paste into Play Console. Publishing is the only
way the app can appear in Play Store search results for "habit tracker" — an APK
hosted on a website never shows up in any app store, no matter how good its SEO is.

## One-time publishing steps (~15 minutes + review wait)

1. Create a Google Play Console developer account at https://play.google.com/console
   ($25 one-time fee, use any Google account).
2. **Create app** → name `Habit Tracker — Streaks & Goals`, type App, free.
3. Upload the bundle: `habit_tracker/android/app-release-bundle.aab` (already built & signed).
4. Paste the listing texts below, upload the icon (`public/icons/icon-512.png`)
   and screenshots (take 4–8 from the app on your phone, portrait).
5. Fill the Data Safety form: **no data collected, no data shared** (everything is
   on-device — this is true and is also a ranking/conversion plus).
6. Content rating questionnaire: Utility/Productivity, no violence/ads/etc → rated 3+.
7. Submit for review. First review typically takes 1–7 days.

> ⚠️ **Play App Signing:** Google re-signs the app with its own key. After the first
> upload, copy the SHA-256 fingerprint from Play Console → Setup → App integrity,
> and add it as a second entry in `public/.well-known/assetlinks.json`, then redeploy
> (`vercel deploy --prod`). Otherwise the Play-installed app shows a browser bar.

## App title (max 30 chars)

```
Habit Tracker — Streaks&Goals
```

## Short description (max 80 chars)

```
Daily habit tracker with streaks, heatmaps, reminders & achievements. Private.
```

## Full description (max 4000 chars — keyword-optimized)

```
Build habits that actually stick. Habit Tracker is a free, beautiful daily habit
tracker and routine planner that keeps you motivated with streaks, achievements,
heatmaps and reminders — while keeping your data 100% private on your device.

🔥 STREAKS THAT KEEP YOU GOING
Check off your daily habits and watch your streak grow. Smart streak logic only
counts scheduled days, so a Mon/Wed/Fri habit never breaks on a Tuesday.

📊 POWERFUL STATS & HEATMAPS
A GitHub-style year heatmap for every habit, weekday breakdowns, 7/30/90-day
consistency scores, best-streak records and total check-ins — see your progress
at a glance.

🏅 ACHIEVEMENTS & LEVELS
Earn 13 badges — from your first check-in to a 100-day iron-will streak — and
level up with XP for every habit you complete and every perfect day.

⏰ HABIT REMINDERS
Set a reminder time on any habit so your routine never slips.

🎨 MAKE IT YOURS
8 gorgeous themes (dark, light, ocean, forest, sunset, rosé, mono, terminal) and
your own photo as the app background. A habit tracker that matches your vibe.

📚 60+ READY-MADE HABITS
Start in seconds with presets across Health, Fitness, Nutrition, Sleep,
Mindfulness, Productivity, Learning, Finance, Social and Digital Wellbeing —
drink water, exercise, read, meditate, journal, sleep early, no junk food and
many more. Or create fully custom habits: daily, specific weekdays, or N times
per week, with simple check-offs or quantity goals (8 glasses, 20 pages…).

🔒 PRIVATE BY DESIGN
No account. No ads. No cloud. No tracking. Your habit data never leaves your
device — export/import anytime as JSON.

✨ MORE GOODIES
• Perfect-day confetti 🎉
• Daily motivational quotes
• Day notes / journaling
• Week grid to fix forgotten days
• Share your streak as an image
• Works fully offline

Whether you want a habit tracker for fitness, a routine tracker for mornings, a
goal tracker for reading, or a simple daily planner for self-care — start today.
The best time to build a habit was yesterday. The second best time is now.
```

## Categorization

- App category: **Productivity** (alt: Health & Fitness — Productivity ranks better for "habit tracker")
- Tags: Habit tracking, Goal setting, Self-improvement, Routine

## Graphic assets

| Asset | Spec | Source |
|---|---|---|
| App icon | 512×512 PNG | `public/icons/icon-512.png` ✅ |
| Feature graphic | 1024×500 PNG | screenshot the hero of `/get.html` and crop, or compose icon + tagline |
| Phone screenshots | ≥2, 16:9–9:16 | Today view, Stats heatmap, Achievements, Themes, Week view |

## ASO keyword notes (how ranking actually works)

- Primary keyword "habit tracker" appears in: title, short description, first
  line of the description — the three highest-weight slots.
- Long-tail keywords woven into the description: daily habit tracker, streak
  tracker, routine planner, goal tracker, habit reminders, self-care planner.
- Ratings & installs dominate ranking. After launch: prompt friends/family for
  5★ reviews in week 1; respond to every review (responsiveness is a signal).
- "No ads, no account, private" converts strongly in this category — it is in
  the short description on purpose.
